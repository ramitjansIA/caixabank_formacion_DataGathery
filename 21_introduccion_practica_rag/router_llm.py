"""El cliente elige quién genera la respuesta con el contexto ya preparado."""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


INSTRUCCIONES = """Responde en español en dos apartados: Consejo público y Registro de auditoría.
Resume el consejo general y atribúyelo a la publicación. Menciona detalles de la llamada únicamente
si están en un segmento de transcripción. Presenta tales detalles como declaraciones de la persona,
sin confirmar su veracidad ni deducir la identidad del interlocutor.
Para el registro de auditoría usa únicamente un Chunk de tipo procedimiento de la versión solicitada.
Si falta ese Chunk, escribe exactamente «No consta en el contexto» en el apartado de registro.
Incluye el ID exacto entre corchetes junto a cada afirmación verificable. Limítate a la evidencia."""


def json_http(url, payload=None, headers=None, *, timeout=120):
    headers = {"Content-Type": "application/json", **(headers or {})}
    data = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
    try:
        with urlopen(Request(url, data=data, headers=headers), timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        detalle = error.read(700).decode(errors="replace")
        raise RuntimeError(f"HTTP {error.code} · {detalle}") from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f"No se pudo consultar {url}: {error}") from error


def construir_prompt(pregunta, chunks):
    bloques = [
        f"[{c['id']}] · {c['tipo']} · {c['version']}\n{c['texto']}"
        for c in chunks
    ]
    return f"Pregunta: {pregunta}\n\nContexto:\n" + "\n\n".join(bloques)


def generar(pregunta, chunks, proveedor="ollama", *, instrucciones=INSTRUCCIONES):
    prompt = construir_prompt(pregunta, chunks)
    if proveedor == "ollama":
        url = os.getenv("AUDIT_OLLAMA_URL", "http://127.0.0.1:11434")
        modelo = os.getenv("AUDIT_OLLAMA_MODEL", "qwen3.5:4b")
        data = json_http(f"{url.rstrip('/')}/api/chat", {
            "model": modelo, "stream": False, "think": False,
            "messages": [
                {"role": "system", "content": instrucciones},
                {"role": "user", "content": prompt},
            ],
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 350},
        })
        respuesta = data.get("message", {}).get("content", "")
    elif proveedor == "gemini":
        modelo = os.getenv("AUDIT_GEMINI_MODEL", "gemini-3.5-flash")
        clave = os.getenv("GEMINI_API_KEY")
        if not clave:
            raise RuntimeError("Define GEMINI_API_KEY en el entorno que ejecuta el cliente.")
        endpoint = "https://generativelanguage.googleapis.com/v1beta/models"
        data = json_http(f"{endpoint}/{quote(modelo, safe='')}:generateContent", {
            "systemInstruction": {"parts": [{"text": instrucciones}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0},
        }, {"x-goog-api-key": clave})
        candidates = data.get("candidates") or [{}]
        partes = candidates[0].get("content", {}).get("parts", [])
        respuesta = "\n".join(p.get("text", "") for p in partes if not p.get("thought"))
    else:
        raise ValueError(f"Proveedor desconocido: {proveedor}")
    if not respuesta.strip():
        raise RuntimeError(f"{proveedor} no devolvió una respuesta de texto.")
    return {"proveedor": proveedor, "modelo": modelo, "respuesta": respuesta.strip()}
