
"""Reúne las salidas del curso en una ficha para revisión humana."""

import json
from hashlib import sha256
from email import policy
from email.parser import BytesParser
from pathlib import Path

RECURSOS = Path(__file__).resolve().parent / "recursos"
EXPEDIENTE = "AUD-2026-017"
LLAMADA = "CALL-002"

def leer_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))

def leer_correo(ruta):
    mensaje = BytesParser(policy=policy.default).parsebytes(ruta.read_bytes())
    cuerpo = mensaje.get_body(preferencelist=("plain",))
    return {
        "id": str(mensaje.get("Message-ID", "")),
        "expediente": str(mensaje.get("X-Expediente", "")),
        "llamada": str(mensaje.get("X-Llamada", "")),
        "asunto": str(mensaje.get("Subject", "")),
        "fecha": str(mensaje.get("Date", "")),
        "texto": cuerpo.get_content().strip() if cuerpo else "",
        "remitente": str(mensaje.get("From", "")),
        "adjuntos": [
            {"nombre": adjunto.get_filename(), "sha256": sha256(adjunto.get_payload(decode=True) or b"").hexdigest()}
            for adjunto in mensaje.iter_attachments()
        ],
    }

def cargar_caso():
    llamada = leer_json(RECURSOS / "llamada.json")
    return {
        "expediente": EXPEDIENTE,
        "llamada": LLAMADA,
        "correo": leer_correo(RECURSOS / "seguimiento_call002.eml"),
        "segmentos": llamada["segmentos"],
        "origen_transcripcion": llamada["origen"],
        "consulta_agente": leer_json(RECURSOS / "consulta_agente.json"),
        "pasajes_rag": leer_json(RECURSOS / "pasajes_rag.json")["pasajes"],
    }

def preparar_ficha(caso, version_requerida="2.0", *, solicitud=2, entrega=3):
    correo = caso["correo"]
    correo_vinculado = bool(
        correo["id"]
        and correo["expediente"] == caso["expediente"]
        and correo["llamada"] == caso["llamada"]
    )
    segmentos = {
        f"{caso['llamada']}-S{s['id']}": s
        for s in caso["segmentos"]
        if s["texto"].strip() and 0 <= s["inicio_s"] < s["fin_s"]
    }
    id_solicitud = f"{caso['llamada']}-S{solicitud}"
    id_entrega = f"{caso['llamada']}-S{entrega}"
    procedimiento = next(
        (
            p for p in caso["pasajes_rag"]
            if p["id"] == "PROC-VISHING-01"
            and p["tipo"] == "procedimiento"
            and p["version"] == version_requerida
            and p["texto"].strip()
        ),
        None,
    )

    controles = [
        {"campo": "Correo vinculado", "evidencia": correo["id"] if correo_vinculado else None},
        {
            "campo": "Identificador, intervalo y credencial solicitada",
            "evidencia": id_solicitud if id_solicitud in segmentos else None,
        },
        {
            "campo": "Declaración sobre si facilitó la credencial",
            "evidencia": id_entrega if id_entrega in segmentos else None,
        },
        {
            "campo": f"Cláusula de registro de PROC-VISHING v{version_requerida}",
            "evidencia": procedimiento["id"] if procedimiento else None,
        },
    ]
    faltantes = [control["campo"] for control in controles if control["evidencia"] is None]
    return {
        "expediente": caso["expediente"],
        "llamada": caso["llamada"],
        "estado": "pendiente_de_evidencia" if faltantes else "listo_para_revision",
        "controles": controles,
        "faltantes": faltantes,
        "evidencias": {
            "correo": correo if correo_vinculado else None,
            "segmentos": segmentos,
            "origen_transcripcion": caso["origen_transcripcion"],
            "procedimiento": procedimiento,
            "consulta_publica": caso["consulta_agente"],
        },
    }
