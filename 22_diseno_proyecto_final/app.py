"""Aplicación integrada de la práctica de diseño del proyecto final."""

import json
import os
from email.message import EmailMessage
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import mkdtemp

import gradio as gr

from agente import consultar
from expediente import RECURSOS, cargar_caso, leer_correo, preparar_ficha

REPO = RECURSOS.parents[1]

def cargar_modulo(nombre, ruta):
    spec = spec_from_file_location(nombre, ruta)
    modulo = module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo

interfaz = cargar_modulo("interfaz_gradio_curso", REPO / "18_interfaces_ia_gradio/app.py")
router = cargar_modulo("router_llm_curso", REPO / "21_introduccion_practica_rag/router_llm.py")

PREGUNTA_AGENTE = (
    "En AUD-2026-017, ¿qué relata CALL-002 sobre la contraseña de banca móvil? "
    "A partir de la llamada, ¿qué recomienda el Banco de España para contrastar "
    "si una llamada sospechosa es auténtica?"
)
QUERY_RAG = (
    "En CALL-002, ¿qué recomienda el Banco de España cuando un supuesto empleado pide la clave? "
    "¿Qué debe registrar el auditor según PROC-VISHING v2.0?"
)
ESTADOS = {
    "listo_para_revision": "Listo para revisión",
    "pendiente_de_evidencia": "Pendiente de evidencia",
}

def identificar_llamada(llamada):
    """Identifica la revisión de la transcripción a la que pertenecen las salidas."""
    return sha256(json.dumps(llamada, sort_keys=True).encode()).hexdigest()

def procesar_correo(archivo):
    ruta = Path(archivo) if archivo else RECURSOS / "seguimiento_call002.eml"
    if ruta.suffix.lower() != ".eml":
        raise gr.Error("Selecciona un archivo .eml.")
    if ruta.stat().st_size > 2_000_000:
        raise gr.Error("El correo debe ocupar menos de 2 MB.")
    correo = leer_correo(ruta)
    filas = [[
        correo["id"], correo["expediente"], correo["llamada"], correo["fecha"], correo["asunto"],
    ]]
    adjuntos = [[a["nombre"], a["sha256"]] for a in correo["adjuntos"]]
    return correo, filas, correo["texto"], adjuntos, None

def preparar_borrador(correo):
    if not correo or not correo["id"] or not correo["remitente"]:
        raise gr.Error("Procesa un correo con From y Message-ID antes de preparar el borrador.")
    mensaje = EmailMessage()
    mensaje["To"] = correo["remitente"]
    mensaje["Subject"] = f"Re: {correo['asunto']}"
    mensaje["In-Reply-To"] = correo["id"]
    mensaje.set_content(
        "Hemos recibido el seguimiento. La evidencia queda pendiente de revisión.\n"
    )
    ruta = Path(mkdtemp(prefix="audit-correo-")) / "borrador_seguimiento.eml"
    ruta.write_bytes(mensaje.as_bytes())
    return str(ruta)

def ejecutar_agente(pregunta, llamada):
    if not pregunta.strip() or len(pregunta) > 600:
        raise gr.Error("Escribe una pregunta de entre 1 y 600 caracteres.")
    try:
        resultado = consultar(pregunta.strip(), llamada)
    except RuntimeError as error:
        raise gr.Error(str(error)) from error
    resultado["pregunta"] = pregunta
    resultado["llamada_hash"] = identificar_llamada(llamada)
    filas = [
        [p["herramienta"], json.dumps(p["argumentos"], ensure_ascii=False),
         p["resultado"].get("modo", p["resultado"].get("url", ""))]
        for p in resultado["traza"]
    ]
    return resultado, resultado["respuesta"], filas, resultado["traza"]

def ejecutar_rag(query, k, proveedor, llamada):
    if not query.strip() or len(query) > 1600:
        raise gr.Error("La Query debe contener entre 1 y 1600 caracteres.")
    url = os.getenv("AUDIT_RAG_URL", "http://127.0.0.1:8011").rstrip("/")
    try:
        recuperados = router.json_http(f"{url}/retrieve", {"query": query, "k": k}, timeout=25)["chunks"]
        # La transcripción procede de la llamada activa, que puede haber cambiado.
        pasajes = [p for p in recuperados if p["tipo"] != "transcripcion"]
        segmentos = [
            {"id": f"{llamada['case']}-S{s['id']}", "tipo": "transcripcion",
             "version": "activa", "texto": s["texto"]}
            for s in llamada["segments"]
        ]
        respuesta = router.generar(query, [*pasajes, *segmentos], proveedor)
    except (RuntimeError, ValueError, KeyError) as error:
        raise gr.Error(str(error)) from error
    evidencia = {
        **respuesta, "query": query, "top_k": k, "pasajes": recuperados,
        "contexto_generacion": [*pasajes, *segmentos],
        "llamada_hash": identificar_llamada(llamada),
    }
    filas = [[p["id"], p["version"], p["tipo"], p["texto"]] for p in recuperados]
    return evidencia, filas, respuesta["respuesta"], evidencia["contexto_generacion"], None

def preparar_revision(llamada, correo, consulta, rag, decision, web, solicitud=None, entrega=None):
    caso = cargar_caso()
    clave = identificar_llamada(llamada)
    caso.update(
        llamada=llamada["case"], segmentos=llamada["segments"],
        origen_transcripcion=llamada["origin"],
        correo=correo or {"id": None}, consulta_agente=None, pasajes_rag=[],
    )
    if consulta and consulta["llamada_hash"] == clave:
        caso["consulta_agente"] = consulta
    if rag and rag["llamada_hash"] == clave:
        caso["pasajes_rag"] = rag["pasajes"]
    # En CALL-002 conocemos las referencias. En un audio nuevo las aporta el revisor.
    if llamada["case"] == "CALL-002":
        solicitud = 2 if solicitud is None else solicitud
        entrega = 3 if entrega is None else entrega
    ficha = preparar_ficha(caso, solicitud=solicitud, entrega=entrega)

    ficha["evidencias"]["captura_web"] = web
    ficha["evidencias"]["kev"] = decision if decision and decision["call_id"] == llamada["case"] else None
    ficha["evidencias"]["rag"] = rag if rag and rag["llamada_hash"] == clave else None
    estado = ESTADOS[ficha["estado"]]
    if llamada["case"] != "CALL-002" and (solicitud is None or entrega is None):
        estado += " · Identifica manualmente los segmentos de una llamada nueva."
    filas = [[c["campo"], c["evidencia"] or "Pendiente"] for c in ficha["controles"]]
    return estado, filas, ficha

def exportar_revision(llamada, correo, consulta, rag, decision, web, solicitud, entrega):
    estado, controles, ficha = preparar_revision(llamada, correo, consulta, rag, decision, web, solicitud, entrega)
    ruta = Path(mkdtemp(prefix="audit-expediente-")) / "ficha_revision.json"
    ruta.write_text(json.dumps(ficha, ensure_ascii=False, indent=2), encoding="utf-8")
    return estado, controles, ficha, str(ruta)

def integrar(*, call, decision, latest_web):
    correo = gr.State(None)
    consulta = gr.State(None)
    rag = gr.State(None)
    with gr.Tab("Correo"):
        archivo = gr.File(label="Correo sintético (.eml)", file_types=[".eml"], type="filepath")
        leer = gr.Button("Procesar correo", variant="primary")
        muestra = gr.Button("Procesar correo de ejemplo CALL-002")
        cabeceras = gr.Dataframe(
            headers=["Message-ID", "Expediente", "Llamada", "Fecha", "Asunto"],
            interactive=False, wrap=True,
        )
        cuerpo = gr.Textbox(label="Texto del correo", lines=4, interactive=False)
        adjuntos = gr.Dataframe(headers=["Adjunto", "SHA-256"], label="Adjuntos", interactive=False)
        borrador_correo = gr.Button("Preparar borrador local")
        descarga_correo = gr.File(label="Borrador de seguimiento", interactive=False)

    with gr.Tab("Agente"):
        pregunta = gr.Textbox(PREGUNTA_AGENTE, label="Pregunta al agente")
        ejecutar = gr.Button("Ejecutar agente", variant="primary")
        respuesta = gr.Textbox(label="Respuesta del agente", lines=5, interactive=False)
        pasos = gr.Dataframe(
            headers=["Herramienta", "Argumentos", "Modo de consulta"],
            interactive=False, wrap=True,
        )
        with gr.Accordion("Traza de herramientas", open=False):
            traza = gr.JSON(label="Solicitudes y observaciones")

    with gr.Tab("RAG"):
        query = gr.Textbox(QUERY_RAG, label="Query")
        with gr.Row():
            k = gr.Radio([1, 4], value=4, label="Top-k")
            proveedor = gr.Radio(["ollama", "gemini"], value="ollama", label="Generador")
        recuperar = gr.Button("Buscar y generar", variant="primary")
        pasajes = gr.Dataframe(
            headers=["Chunk", "Versión", "Tipo", "Texto"], interactive=False, wrap=True,
        )
        borrador = gr.Textbox(label="Respuesta con contexto recuperado", lines=6, interactive=False)
        with gr.Accordion("Contexto enviado al generador", open=False):
            contexto = gr.JSON(label="Pasajes y segmentos activos")
        tts = gr.Button("Escuchar respuesta")
        audio = gr.Audio(label="Lectura con Piper", interactive=False)

    with gr.Tab("Expediente final"):
        gr.Markdown("Actualiza la ficha después de cargar una evidencia o cambiar de llamada.")
        with gr.Accordion("Identificar segmentos de una llamada nueva", open=False):
            gr.Markdown("Introduce el número de la fila que respalda cada campo. En CALL-002 se usan S2 y S3 por defecto.")
            with gr.Row():
                solicitud = gr.Number(label="Segmento de la solicitud", precision=0, minimum=1)
                entrega = gr.Number(label="Segmento sobre si facilitó la credencial", precision=0, minimum=1)
        revisar = gr.Button("Actualizar ficha", variant="primary")
        estado = gr.Textbox(label="Estado de preparación", interactive=False)
        controles = gr.Dataframe(headers=["Control", "Evidencia"], interactive=False, wrap=True)
        ficha = gr.JSON(label="Evidencias de la ficha")
        exportar = gr.Button("Preparar descarga JSON")
        descarga = gr.File(label="Ficha de revisión", interactive=False)

    salidas_correo = [correo, cabeceras, cuerpo, adjuntos, descarga_correo]
    leer.click(procesar_correo, archivo, salidas_correo, api_name="procesar_correo")
    muestra.click(lambda: procesar_correo(None), outputs=salidas_correo, api_name="correo_ejemplo")
    borrador_correo.click(preparar_borrador, correo, descarga_correo, api_name="borrador_correo")
    ejecutar.click(ejecutar_agente, [pregunta, call], [consulta, respuesta, pasos, traza], api_name="agente")
    recuperar.click(ejecutar_rag, [query, k, proveedor, call], [rag, pasajes, borrador, contexto, audio], api_name="rag")
    tts.click(interfaz.speak, borrador, audio, api_name="leer_respuesta_rag")
    entradas = [call, correo, consulta, rag, decision, latest_web, solicitud, entrega]
    revisar.click(preparar_revision, entradas, [estado, controles, ficha], api_name="ficha").success(
        lambda: None, outputs=descarga, api_visibility="private",
    )
    exportar.click(exportar_revision, entradas, [estado, controles, ficha, descarga], api_name="exportar")

def crear_app():
    return interfaz.build_demo(llamada_inicial="CALL-002", integracion=integrar)

if __name__ == "__main__":
    os.environ.setdefault("AUDIT_GRADIO_PORT", "7875")
    interfaz.launch(crear_app())
