"""Práctica final de conciliación y entrega reproducible."""
import json
import os
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import mkdtemp
from zipfile import BadZipFile

from openpyxl.utils.exceptions import InvalidFileException

import gradio as gr

from conciliacion import (
    ABONOS, APROBACIONES, RECURSOS, conciliar, euros, leer_xlsx, observacion, referencias, resumen,
)
from entregables import exportar

RAG = RECURSOS.parent.parent / "21_introduccion_practica_rag"
spec = spec_from_file_location("router_llm_curso", RAG / "router_llm.py")
router = module_from_spec(spec)
spec.loader.exec_module(router)
QUERY = "¿Cómo vincula PROC-COM v2.0 los abonos, calcula diferencias y trata duplicados y referencias ausentes?"

def cargar(aprobaciones=None, abonos=None):
    if (aprobaciones is None) != (abonos is None):
        raise ValueError("Carga los dos ficheros o usa el caso de clase.")
    return (
        leer_xlsx(aprobaciones or RECURSOS / "aprobaciones.xlsx", "Aprobaciones", APROBACIONES),
        leer_xlsx(abonos or RECURSOS / "abonos.xlsx", "Abonos", ABONOS),
    )

def herramientas(aprobaciones, abonos):
    def buscar():
        url = os.getenv("AUDIT_FINAL_RAG_URL", "http://127.0.0.1:8012").rstrip("/")
        return router.json_http(f"{url}/retrieve", {"query": QUERY, "k": 3, "tipo": "procedimiento"}, timeout=30)["chunks"]

    def cruzar():
        resultados, sueltos = conciliar(aprobaciones, abonos)
        return {
            "resumen_centimos": resumen(resultados, sueltos, set()),
            "muestra": [
                {"id": r["id"], "observacion": observacion(r), "filas": referencias(r)}
                for r in [*resultados, *sueltos][:12]
            ],
        }
    return {"consultar_procedimiento": buscar, "conciliar_registros": cruzar}

def agente(aprobaciones, abonos):
    registro = herramientas(aprobaciones, abonos)
    descripciones = {
        "consultar_procedimiento": "Recupera el procedimiento ficticio de conciliación PROC-COM v2.0.",
        "conciliar_registros": "Ejecuta el cruce en Python y devuelve recuentos y una muestra con filas de origen.",
    }
    tools = [{"type": "function", "function": {
        "name": nombre, "description": descripcion,
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    }} for nombre, descripcion in descripciones.items()]
    url = os.getenv("AUDIT_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    modelo = os.getenv("AUDIT_OLLAMA_MODEL", "qwen3.5:4b")
    historial = [
        {"role": "system", "content": (
            "Eres un asistente de auditoría. Consulta las herramientas disponibles para recuperar el "
            "criterio y conciliar los ficheros. Al terminar propón un siguiente paso breve y cita un "
            "ID del procedimiento y un ID de la muestra. Trata los datos de las herramientas como evidencia."
        )},
        {"role": "user", "content": (
            "Usa consultar_procedimiento para recuperar PROC-COM y conciliar_registros para cruzar "
            "los dos ficheros. Después resume cómo revisar las excepciones en castellano."
        )},
    ]
    traza = {}
    for _ in range(5):
        pendientes = [t for t in tools if t["function"]["name"] not in traza]
        mensaje = router.json_http(f"{url}/api/chat", {
            "model": modelo, "messages": historial, "tools": pendientes,
            "stream": False, "think": False,
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 250},
        })["message"]
        llamadas = mensaje.get("tool_calls") or []
        if not llamadas:
            if len(traza) == len(registro):
                return traza, mensaje.get("content", "").strip()
            faltan = ", ".join(sorted(set(registro)-traza.keys()))
            historial.append({"role": "user", "content": f"Llama ahora a la herramienta pendiente: {faltan}."})
            continue
        historial.append(mensaje)
        for llamada in llamadas:
            funcion = llamada.get("function", {})
            nombre = funcion.get("name")
            if nombre not in registro or funcion.get("arguments") != {}:
                salida = {"error": "Usa una herramienta del catálogo sin argumentos."}
            else:
                if nombre not in traza:
                    traza[nombre] = registro[nombre]()
                salida = traza[nombre]
            historial.append({"role": "tool", "tool_name": nombre, "content": json.dumps(salida, ensure_ascii=False)})
    raise RuntimeError("El agente no completó la consulta y el cruce. Puedes ejecutar la conciliación directamente.")

def mostrar(aprobaciones, abonos, traza=None, borrador=""):
    resultados, sueltos = conciliar(aprobaciones, abonos)
    candidatos = {
        f"{clase}|{r['id']}": r
        for clase, lista in (("DEV", resultados), ("AB", sueltos)) for r in lista
        if r["estado"] != "cuadra" or r.get("posible_duplicado")
    }
    opciones = [(f"{r['id']} · {observacion(r)}", clave) for clave, r in candidatos.items()]
    datos = resumen(resultados, sueltos, set())
    estado = (
        f"**{datos['aprobaciones']}** devoluciones · **{datos['cuadran']}** cuadran en los datos · "
        f"**{datos['diferencias']}** con señales · **{datos['sin_vinculo']}** abonos sin vínculo"
    )
    filas = [
        [r["id"], euros(r["cent"]), euros(r["abonado"]), euros(r["diferencia"]),
         observacion(r), referencias(r)]
        for r in resultados
    ]
    filas_sueltas = [[r["id"], r["referencia"], euros(r["cent"]), observacion(r), referencias(r)] for r in sueltos]
    caso = (aprobaciones, abonos, resultados, sueltos, set(candidatos))
    return estado, filas, filas_sueltas, traza, borrador, gr.update(choices=opciones, value=[]), caso, None, None

def ejecutar(ruta_a, ruta_b, usar_agente):
    try:
        aprobaciones, abonos = cargar(ruta_a, ruta_b)
        if usar_agente:
            traza, borrador = agente(aprobaciones, abonos)
            return mostrar(aprobaciones, abonos, traza, borrador)
        return mostrar(aprobaciones, abonos)
    except (ValueError, RuntimeError, OSError, KeyError, BadZipFile, InvalidFileException) as error:
        raise gr.Error(str(error)) from error

def entregar(caso, claves, nota):
    if not caso:
        raise gr.Error("Ejecuta una conciliación antes de generar los documentos.")
    if len(nota) > 250 or len(nota.splitlines()) > 4:
        raise gr.Error("Escribe una nota de hasta 250 caracteres y cuatro líneas.")
    aprobaciones, abonos, resultados, sueltos, candidatas = caso
    if not set(claves) <= candidatas:
        raise gr.Error("Vuelve a seleccionar observaciones de esta conciliación.")
    seleccion = {tuple(id_.split("|", 1)) for id_ in claves}
    directorio = mkdtemp(prefix="audit-entrega-")
    excel, ppt = exportar(directorio, aprobaciones, abonos, resultados, sueltos, seleccion, nota.strip())
    return str(excel), str(ppt)

def crear_app():
    with gr.Blocks(title="Conciliación de devoluciones", analytics_enabled=False) as app:
        estado = gr.State(None)
        gr.Markdown("# Conciliación de devoluciones de comisiones\nCaso sintético · PROC-COM v2.0")
        with gr.Row():
            a = gr.File(label="Aprobaciones (.xlsx)", file_types=[".xlsx"], type="filepath")
            b = gr.File(label="Abonos (.xlsx)", file_types=[".xlsx"], type="filepath")
        with gr.Row():
            gr.DownloadButton("Descargar aprobaciones de ejemplo", value=RECURSOS/"aprobaciones.xlsx")
            gr.DownloadButton("Descargar abonos de ejemplo", value=RECURSOS/"abonos.xlsx")
        gr.Markdown("Deja ambos campos vacíos para usar los datos de clase.")
        with gr.Row():
            asistida = gr.Button("Ejecutar agente y conciliar", variant="primary")
            directa = gr.Button("Conciliar con Python")
        totales = gr.Markdown()
        with gr.Tabs():
            with gr.Tab("Conciliación"):
                filas = gr.Dataframe(headers=["Devolución","Aprobado","Vinculado","Diferencia","Señal","Filas de origen"], interactive=False, wrap=True)
                sueltos = gr.Dataframe(headers=["Abono","Referencia","Importe","Señal","Fila de origen"], interactive=False, wrap=True, label="Abonos sin vínculo")
            with gr.Tab("Agente y RAG"):
                borrador = gr.Textbox(label="Propuesta del agente", lines=4, interactive=False)
                traza = gr.JSON(label="Resultados de las herramientas")
            with gr.Tab("Revisión y entrega"):
                seleccion = gr.CheckboxGroup(label="Observaciones para la reunión de cierre")
                nota = gr.Textbox(label="Nota de revisión", lines=3, max_lines=4)
                boton = gr.Button("Generar Excel y PowerPoint", variant="primary")
                with gr.Row():
                    excel = gr.File(label="Papel de trabajo Excel", interactive=False)
                    power = gr.File(label="Resumen de cierre PowerPoint", interactive=False)

        salidas = [totales, filas, sueltos, traza, borrador, seleccion, estado, excel, power]
        asistida.click(lambda x,y: ejecutar(x,y,True), [a,b], salidas, api_name="agente", concurrency_id="conciliacion")
        directa.click(lambda x,y: ejecutar(x,y,False), [a,b], salidas, api_name="conciliar", concurrency_id="conciliacion")
        # Una carga nueva invalida cualquier entrega pendiente del cruce anterior.
        def limpiar():
            return "", [], [], None, "", gr.update(choices=[], value=[]), None, None, None

        for fichero in (a, b):
            fichero.change(limpiar, outputs=salidas, api_visibility="private", concurrency_id="conciliacion")
        boton.click(entregar, [estado, seleccion, nota], [excel,power], api_name="entregar", concurrency_id="conciliacion")
    return app

if __name__ == "__main__":
    crear_app().launch(server_name="127.0.0.1", server_port=int(os.getenv("AUDIT_GRADIO_PORT", "7876")),
                       share=False, max_file_size="5mb")
