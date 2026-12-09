"""Servidor de Retrieval para un corpus pequeño. Usa Ollama para los Embeddings."""

import argparse
import json
import math
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

RAIZ = Path(__file__).resolve().parent


def crear_embedder(url, modelo):
    def embed(textos):
        body = json.dumps({"model": modelo, "input": textos, "truncate": False}).encode()
        request = Request(f"{url.rstrip('/')}/api/embed", data=body,
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=90) as response:
            return json.load(response)["embeddings"]

    return embed


def normalizar(vector):
    norma = math.hypot(*vector)
    if not norma or not math.isfinite(norma):
        raise ValueError("El Embedding debe ser finito y distinto de cero.")
    return [valor / norma for valor in vector]


def cargar_chunks(ruta):
    documentos = json.loads(ruta.read_text(encoding="utf-8"))
    chunks = []
    ids = set()
    for doc in documentos:
        metadata = {k: doc[k] for k in ("titulo", "fuente", "version", "tipo")}
        for chunk in doc["chunks"]:
            if chunk["id"] in ids or not chunk["texto"].strip():
                raise ValueError(f"Chunk duplicado o vacío: {chunk['id']}")
            ids.add(chunk["id"])
            chunks.append({**metadata, **chunk, "documento": doc["id"]})
    if not chunks:
        raise ValueError("El corpus debe contener al menos un Chunk.")
    return chunks


class Retriever:
    def __init__(self, chunks, embed, modelo):
        self.chunks = {chunk["id"]: chunk for chunk in chunks}
        self.embed = embed
        self.modelo = modelo
        textos = [f"{c['titulo']}\n{c['texto']}" for c in chunks]
        self.index = [(c, normalizar(v)) for c, v in zip(chunks, embed(textos), strict=True)]

    def buscar(self, query, k, tipo=None):
        if not isinstance(query, str) or not query.strip() or len(query) > 1600:
            raise ValueError("query debe contener entre 1 y 1600 caracteres.")
        if type(k) is not int or not 1 <= k <= 20:
            raise ValueError("k debe ser un entero entre 1 y 20.")
        tipos = {c["tipo"] for c in self.chunks.values()}
        if tipo is not None and (not isinstance(tipo, str) or tipo not in tipos):
            raise ValueError("Tipo de fuente desconocido.")
        (vector,) = self.embed([query])
        query_vector = normalizar(vector)
        resultados = [
            {**chunk, "score": math.fsum(a * b for a, b in zip(query_vector, v, strict=True))}
            for chunk, v in self.index if tipo is None or chunk["tipo"] == tipo
        ]
        resultados.sort(key=lambda c: (-c["score"], c["id"]))
        return resultados[:k]


def crear_servidor(retriever, host, port):
    class Handler(BaseHTTPRequestHandler):
        def responder(self, status, data):
            body = json.dumps(data, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self.responder(200, {"chunks": len(retriever.chunks), "embedding_model": retriever.modelo})
            else:
                self.responder(404, {"error": "Ruta desconocida."})

        def do_POST(self):
            if self.path not in {"/retrieve", "/context"}:
                self.responder(404, {"error": "Ruta desconocida."})
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length <= 32_000:
                    raise ValueError("Tamaño de petición no admitido.")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError("La petición debe ser un objeto JSON.")
                if self.path == "/context":
                    ids = payload.get("ids")
                    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
                        raise ValueError("ids debe ser una lista de identificadores.")
                    chunks = [retriever.chunks[i] for i in ids]
                else:
                    chunks = retriever.buscar(payload.get("query"), payload.get("k", 3), payload.get("tipo"))
            except (ValueError, KeyError) as error:
                self.responder(400, {"error": str(error)})
                return
            except (URLError, TimeoutError):
                self.responder(502, {"error": "Ollama no pudo generar el Embedding de la Query."})
                return
            self.responder(200, {"chunks": chunks})

    return ThreadingHTTPServer((host, port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=RAIZ / "recursos/corpus.json")
    parser.add_argument("--port", type=int, default=8011)
    args = parser.parse_args()
    model = os.getenv("AUDIT_EMBED_MODEL", "bge-m3")
    url = os.getenv("AUDIT_OLLAMA_URL", "http://127.0.0.1:11434")
    embed = crear_embedder(url, model)
    try:
        retriever = Retriever(cargar_chunks(args.corpus), embed, model)
    except (URLError, TimeoutError) as error:
        parser.exit(1, f"No se pudo indexar con Ollama. Comprueba el servidor y ejecuta ollama pull {model}.\n{error}\n")
    with crear_servidor(retriever, "127.0.0.1", args.port) as servidor:
        print(f"Retrieval disponible en http://127.0.0.1:{args.port} · {len(retriever.chunks)} Chunks", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
