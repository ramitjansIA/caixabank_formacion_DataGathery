"""Expediente de auditoría. Ejecuta este archivo desde el entorno de la sesión."""

import hashlib
import io
import json
import os
import re
import time
import wave
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen
from urllib.robotparser import RobotFileParser

import gradio as gr
from bs4 import BeautifulSoup


SESSION = Path(__file__).resolve().parent
REPO = SESSION.parent
WEB = REPO / "14_automatizacion_web_ii" / "recursos"
VOICE = REPO / "15_automatizacion_por_voz" / "recursos"
DECISIONS = REPO / "17_modelos_decision_ia_generativa" / "recursos"
ARTIFACTS = SESSION / "artifacts"
CASE_ID = "AUD-2026-017"
AUDIO_DEMO = VOICE / "CALL-001.wav"
ARTICLE = "https://clientebancario.bde.es/pcb/es/blog/vishing.html"
USER_AGENT = "AuditEvidenceCourse/1.0"
QWEN = "Qwen/Qwen2.5-1.5B-Instruct"
QWEN_REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
DEFAULT_QUESTION = (
    "¿Qué dice la persona que envió después? Responde con el tipo de mensaje y cita "
    "el identificador de la fila. Los IDs son los números entre corchetes al inicio de cada segmento."
)
CALLS = ["CALL-001", "CALL-002", "Audio propio"]
KEV_QUESTION = "What does the report say about any request for a banking password during the suspicious call?"
KEV_OPTIONS = {
    "not_reported": "There is no information about what was requested in the suspicious call.",
    "explicit_request": "A password was requested during the suspicious call.",
    "explicit_denial": "The customer states that no password was requested during the suspicious call.",
}
SIGNALS = {
    "not_reported": ("Información insuficiente", "Solicitar más evidencia"),
    "explicit_request": ("Presente", "Derivar a revisión prioritaria"),
    "explicit_denial": ("Ausente", "Registrar la ausencia de esta señal"),
}
SEGMENT_HEADERS = ["Segmento", "Inicio (s)", "Fin (s)", "Transcripción"]
CITATION_HEADERS = ["Referencia", "Texto de la fuente"]
CITATION_PATTERN = r"\[((?:W)?\d+)\]"

CSS = """
.gradio-container { max-width: 1180px !important; margin: 0 auto; }
#case-header { margin: 16px 0 8px; padding: 18px 22px; background: #eaf3f7;
  border-left: 5px solid #007b80; border-radius: 0 8px 8px 0; color: #09374d; }
#case-header h1 { margin: 0 0 5px; font-size: clamp(1.6rem, 3vw, 2.4rem); color: #09374d; }
#case-header p { margin: 0; color: #254958; }
"""


def read_json(path):
    return json.loads(path.read_bytes())


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def write_artifact(directory, name, data):
    """Escribe el JSON completo antes de sustituir el archivo visible."""
    directory.mkdir(parents=True, exist_ok=True)
    contents = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    with NamedTemporaryFile("w", dir=directory, encoding="utf-8", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_text(contents, encoding="utf-8")
        temporary.replace(directory / name)
    finally:
        temporary.unlink(missing_ok=True)
    return directory / name


# 1. Evidencias web. La comparación de aula conserva el ámbito de Web II.
def web_evidence():
    baseline = read_json(WEB / "web_i_public_alerts.json")
    saved = {item["url"]: item for item in baseline["items"]}
    html = BeautifulSoup((WEB / "captura_simulada.html").read_bytes(), "html.parser")
    current = {}
    for record in html.select("main[data-scope] article.publication"):
        link = record.select_one(".publication-title a[href]")
        day = record.select_one(".publication-date")
        current[link["href"]] = {
            "title": link.get_text(" ", strip=True),
            "published_date": datetime.strptime(day.get_text(strip=True), "%d/%m/%Y").date().isoformat(),
        }

    changes = []
    for url in sorted(saved.keys() | current.keys()):
        before, after = saved.get(url), current.get(url)
        if before is None:
            label = "Añadido en la simulación"
        elif after is None:
            label = "No observado en la simulación"
        elif any(before[field] != after[field] for field in ("title", "published_date")):
            label = "Modificado en la simulación"
        else:
            continue
        changes.append([label, before["title"] if before else "", after["title"] if after else "", url])
    return baseline["items"], changes


class SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        destination = urlsplit(newurl)
        if destination.scheme != "https" or destination.netloc != urlsplit(ARTICLE).netloc:
            raise ValueError("La fuente ha redirigido fuera del sitio configurado.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def capture_article():
    """Repite la consulta a una sola página, como en la demostración de Web I."""
    opener = build_opener(SameHostRedirect())
    robots = RobotFileParser()
    url = urlsplit(ARTICLE)
    with opener.open(Request(f"{url.scheme}://{url.netloc}/robots.txt",
                             headers={"User-Agent": USER_AGENT}), timeout=12) as response:
        rules = response.read(256_001)
        if len(rules) > 256_000 or response.headers.get_content_type() != "text/plain":
            raise ValueError("No se pudo interpretar el robots.txt de la fuente.")
        robots.parse(rules.decode("utf-8-sig").splitlines())
    if not robots.can_fetch(USER_AGENT, ARTICLE):
        raise ValueError("robots.txt restringe el acceso a este artículo.")

    time.sleep(1.5)
    with opener.open(Request(ARTICLE, headers={"User-Agent": USER_AGENT}), timeout=15) as response:
        if response.geturl() != ARTICLE or response.headers.get_content_type() != "text/html":
            raise ValueError("La página ha cambiado de dirección o de formato.")
        body = response.read(2_000_001)
    if len(body) > 2_000_000:
        raise ValueError("La página supera el tamaño previsto para la práctica.")
    heading = BeautifulSoup(body, "html.parser").select_one("h1")
    if heading is None:
        raise ValueError("La página no contiene el título esperado.")
    return {
        "case_id": CASE_ID, "sesion": "session_06", "url": ARTICLE,
        "capturado_utc": datetime.now(UTC).isoformat(),
        "titulo": heading.get_text(" ", strip=True), "sha256_html": sha256(body),
    }


def refresh_web():
    try:
        previous_file = ARTIFACTS / "captura_bde.json"
        previous = read_json(previous_file) if previous_file.is_file() else {}
        current = capture_article()
        write_artifact(ARTIFACTS, previous_file.name, current)
    except (OSError, ValueError) as error:
        return f"Captura en directo no disponible. Puedes seguir con las evidencias guardadas. {error}", None
    title = previous.get("titulo")
    if title is None:
        status = "Primera captura en directo de esta práctica"
    elif title != current["titulo"]:
        status = f"El título ha cambiado desde la captura anterior ({title})"
    else:
        status = "El título coincide con la última captura en directo"
    return f"{status}. {current['titulo']} · {current['capturado_utc']}", current


# 2. Llamadas. El micrófono de consulta se procesa por separado.
def segment_rows(segments):
    return [[f"S{s['id']}", s["inicio_s"], s["fin_s"], s["texto"]] for s in segments]


def stored_call(case):
    if case == "CALL-001":
        saved = read_json(VOICE / "CALL-001_respaldo.json")
        if sha256(AUDIO_DEMO.read_bytes()) != saved["audio_sha256"]:
            raise ValueError("El respaldo no corresponde al WAV de CALL-001.")
        return str(AUDIO_DEMO), saved["segmentos"], "Transcripción de respaldo · CALL-001"
    if case == "CALL-002":
        saved = read_json(DECISIONS / "casos_aula.json")["call_002"]
        return None, saved["segmentos"], "Transcripción sintética en inglés · CALL-002"
    return None, [], "Graba un audio sintético o sube un archivo y pulsa Transcribir."


def call_outputs(case, segments, origin, **metadata):
    references = [(f"[{s['id']}] · {s['inicio_s']:g}–{s['fin_s']:g} s", s["id"]) for s in segments]
    return (
        {"case": case, "segments": segments, "origin": origin, **metadata},
        segment_rows(segments), origin,
        gr.update(choices=references, value=[value for _, value in references]),
    )


def change_call(case):
    audio, segments, origin = stored_call(case)
    return audio, *call_outputs(case, segments, origin)


def new_audio(audio):
    origin = (
        "Audio propio listo · pulsa Transcribir para incorporarlo al contexto."
        if audio else "Graba un audio sintético o sube un archivo y pulsa Transcribir."
    )
    return "Audio propio", *call_outputs(
        "Audio propio", [], origin,
    )


@lru_cache(maxsize=1)
def whisper():
    from faster_whisper import WhisperModel

    return WhisperModel("base", device="cpu", compute_type="int8", local_files_only=True)


def recording_samples(audio):
    if not audio:
        raise gr.Error("Carga el WAV o graba un audio antes de transcribir.")
    from faster_whisper.audio import decode_audio

    samples = decode_audio(audio, sampling_rate=16_000)
    if not 0 < len(samples) <= 90 * 16_000:
        raise gr.Error("Usa una grabación de entre 0 y 90 segundos.")
    return samples


def transcribe(audio, language="es"):
    try:
        samples = recording_samples(audio)
        segments, info = whisper().transcribe(samples, language=language, beam_size=5, vad_filter=True)
        return [
            {"id": i, "inicio_s": round(s.start, 2), "fin_s": round(s.end, 2), "texto": s.text.strip()}
            for i, s in enumerate(segments, start=1)
        ], info.language
    except gr.Error:
        raise
    except (OSError, RuntimeError, ValueError) as error:
        raise gr.Error(f"faster-whisper no pudo transcribir el audio. Revisa la preparación del README. {error}") from error


def transcribe_call(audio):
    digest = sha256(Path(audio).read_bytes()) if audio else None
    case = "CALL-001" if digest == sha256(AUDIO_DEMO.read_bytes()) else "Audio propio"
    segments, language = transcribe(audio, language="es" if case == "CALL-001" else None)
    if not segments:
        raise gr.Error("No se detectó voz. Comprueba el archivo o conserva la transcripción guardada.")
    return case, *call_outputs(
        case, segments, f"Transcripción en directo con faster-whisper · {case}",
        audio_sha256=digest, language=language,
    )


def transcribe_question(audio):
    segments, _ = transcribe(audio)
    if not segments:
        raise gr.Error("No se detectó voz en la pregunta.")
    return " ".join(segment["texto"] for segment in segments)


# 3. Consulta, puntuación de opciones y síntesis.
@lru_cache(maxsize=1)
def load_qwen():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu":
        torch.set_num_threads(min(4, os.cpu_count() or 1))
    tokenizer = AutoTokenizer.from_pretrained(QWEN, revision=QWEN_REVISION, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        QWEN, revision=QWEN_REVISION, local_files_only=True, use_safetensors=True,
        dtype=torch.float16 if device == "cuda" else torch.float32,
    ).to(device).eval()
    return model, tokenizer, device


def generate_answer(question, sources):
    import torch

    try:
        model, tokenizer, device = load_qwen()
    except (OSError, RuntimeError, ValueError) as error:
        raise gr.Error("No se pudo cargar Qwen desde la caché. Comprueba la descarga indicada en el README.") from error
    context = "\n".join(f"[{key}] {value}" for key, value in sources.items())
    instructions = (
        "Redactas un borrador de auditoría en español. Basa las respuestas "
        "únicamente en los segmentos aportados. Cita IDs entre corchetes. "
        "Si falta información, responde «No consta en la transcripción»."
    )
    if any(key.startswith("W") for key in sources):
        instructions += " Las referencias W son titulares públicos. Úsalas solo como contexto web."
    messages = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": f"Segmentos:\n{context}\n\n{question}"},
    ]
    inputs = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt",
    ).to(device)
    with torch.inference_mode():
        ids = model.generate(**inputs, max_new_tokens=128, do_sample=False)
    return tokenizer.decode(ids[0, inputs["input_ids"].shape[-1]:], skip_special_tokens=True).strip()


def ask_qwen(question, call, selected, include_web, latest_web):
    question = question.strip()
    if not question or len(question) > 600:
        raise gr.Error("Escribe una pregunta de entre 1 y 600 caracteres.")
    sources = {
        str(s["id"]): s["texto"]
        for s in call["segments"] if s["id"] in (selected or [])
    }
    if include_web:
        public, _ = web_evidence()
        sources.update({
            f"W{i}": f"{item['title']} · {item['url']}"
            for i, item in enumerate(public, start=1)
        })
        if latest_web:
            sources[f"W{len(public) + 1}"] = f"{latest_web['titulo']} · {latest_web['url']}"
    if not sources:
        raise gr.Error("Selecciona al menos un segmento o añade los titulares como contexto.")
    answer = generate_answer(question, sources)
    references = dict.fromkeys(re.findall(CITATION_PATTERN, answer))
    cited = [[tag, sources[tag]] for tag in references if tag in sources]
    invalid = [tag for tag in references if tag not in sources]
    status = "Las referencias existen. Comprueba si el texto respalda cada afirmación."
    if invalid:
        status = f"Referencias que no existen en el contexto enviado: {', '.join(invalid)}. Revisa el borrador."
    elif not cited:
        status = "El borrador no incluye referencias reconocibles. Revisa el contexto y ajusta la pregunta."
    return answer, cited, status


def kev_rank(segments, question, options):
    base = os.environ.get("AUDIT_KEV_URL", "http://127.0.0.1:8008").rstrip("/")
    headers = {"Content-Type": "application/json"}
    if key := os.environ.get("KEV_API_KEY"):
        headers["Authorization"] = f"Bearer {key}"
    data = {
        "model": "kev-latest",
        "state": "\n".join(f"[{s['id']}] {s['texto']}" for s in segments),
        "questions": {"senal": {"type": "choice", "instructions": question, "criteria": options}},
    }
    request = Request(f"{base}/v1/systemone", data=json.dumps(data).encode(), headers=headers)
    try:
        with urlopen(request, timeout=60) as response:
            result = json.load(response)["answers"]["senal"]
        scores = {key: float(result["probabilities"][key]) for key in options}
        if result["choice"] not in scores:
            raise ValueError("Opción desconocida")
        return result["choice"], scores
    except (URLError, TimeoutError) as error:
        raise gr.Error(f"Kev no responde en {base}. Comprueba /v1/models y arranca Kev según el README.") from error
    except (KeyError, TypeError, ValueError) as error:
        raise gr.Error("La respuesta de Kev no coincide con el contrato de la sesión 17.") from error


def prepare_kev_text(call, audio):
    segments = call["segments"]
    if call["case"] != "Audio propio" or not segments:
        raise gr.Error("Graba o sube un audio propio y transcríbelo en Llamadas.")
    if not audio or sha256(Path(audio).read_bytes()) != call["audio_sha256"]:
        raise gr.Error("El audio ha cambiado. Transcribe la grabación activa de nuevo.")
    if call["language"] == "en":
        return "\n".join(f"[{s['id']}] {s['texto']}" for s in segments)

    try:
        samples = recording_samples(audio)
        lines = []
        for segment in segments:
            start = round(segment["inicio_s"] * 16_000)
            end = round(segment["fin_s"] * 16_000)
            translated, _ = whisper().transcribe(
                samples[start:end], task="translate", language=call["language"], beam_size=5,
            )
            text = " ".join(part.text.strip() for part in translated)
            lines.append(f"[{segment['id']}] {text}")
        return "\n".join(lines)
    except (OSError, RuntimeError, ValueError) as error:
        raise gr.Error("No se pudo preparar el inglés. Puedes escribirlo conservando los IDs.") from error


def reviewed_kev_segments(segments, english):
    if not segments:
        raise gr.Error("Transcribe el audio propio antes de evaluar la señal.")
    lines = [line.strip() for line in (english or "").splitlines() if line.strip()]
    if len(lines) != len(segments):
        raise gr.Error("Prepara el texto en inglés con una línea por segmento de la transcripción.")
    reviewed = []
    for segment, line in zip(segments, lines):
        prefix = f"[{segment['id']}]"
        text = line.removeprefix(prefix).strip()
        if not line.startswith(prefix) or not text:
            raise gr.Error(f"Conserva el orden y añade el texto en inglés después de {prefix}.")
        reviewed.append({**segment, "texto": text, "texto_original": segment["texto"]})
    return reviewed


def classify_call(call, english=""):
    case = call["case"]
    if case == "Audio propio":
        segments = reviewed_kev_segments(call["segments"], english)
        origin = "Audio propio · texto en inglés enviado por el usuario"
    else:
        fixtures = {"CALL-001": "call_001_en", "CALL-002": "call_002"}
        segments = read_json(DECISIONS / "casos_aula.json")[fixtures[case]]["segmentos"]
        origin = "Traducción didáctica de CALL-001" if case == "CALL-001" else "Texto sintético de CALL-002"
    choice, scores = kev_rank(segments, KEV_QUESTION, KEV_OPTIONS)
    label, action = SIGNALS[choice]
    decision = {
        "call_id": case, "origen": origin, "pregunta": KEV_QUESTION, "opcion": choice,
        "puntuaciones": scores, "accion_propuesta": action, "segmentos": segments,
    }
    if case == "Audio propio":
        decision["audio_sha256"] = call["audio_sha256"]
    return (
        f"{label} · Propuesta: {action}. Pendiente de revisión humana.",
        [[SIGNALS[key][0], round(100 * value, 1)] for key, value in scores.items()],
        segment_rows(segments), origin, decision,
    )


@lru_cache(maxsize=1)
def piper_voice():
    from piper_tts import PiperVoice

    model = Path(os.environ.get("AUDIT_PIPER_MODEL", SESSION / "models" / "es_ES-davefx-medium.onnx"))
    if not model.is_file() or not Path(f"{model}.json").is_file():
        raise gr.Error("Falta la voz de Piper. Descarga el archivo ONNX y su configuración según el README.")
    return PiperVoice.load(model)


def speak(answer):
    if not answer.strip():
        raise gr.Error("Genera un borrador antes de escucharlo.")
    import numpy as np

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        piper_voice().synthesize_wav(re.sub(CITATION_PATTERN, "", answer), audio)
    buffer.seek(0)
    with wave.open(buffer, "rb") as audio:
        samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
        return audio.getframerate(), samples


# 4. Interfaz. Cada click conecta componentes con funciones Python.
def build_demo(extension=None, *, llamada_inicial="CALL-001", integracion=None):
    public, history = web_evidence()
    example_audio, initial_segments, origin = stored_call(llamada_inicial)
    initial_call = {"case": llamada_inicial, "segments": initial_segments, "origin": origin}
    with gr.Blocks(title="Mesa de revisión · AUD-2026-017", analytics_enabled=False) as demo:
        call = gr.State(initial_call)
        latest_web = gr.State(None)
        decision = gr.State(None)
        gr.Markdown("# Mesa de revisión de auditoría\nAUD-2026-017 · Llamadas de suplantación",
                    elem_id="case-header")
        case = gr.Dropdown(CALLS, value=llamada_inicial, label="Llamada del expediente", interactive=True)
        with gr.Tab("Evidencias web"):
            gr.Dataframe(
                [[item["published_date"], item["title"], item["url"]] for item in public],
                headers=["Fecha", "Publicación", "Fuente"], datatype="str", interactive=False,
                label="Banco de España · Selección guardada",
            )
            with gr.Accordion("Histórico simulado de Web II", open=False):
                gr.Dataframe(history, headers=["Cambio", "Título anterior", "Título observado", "Fuente"],
                             datatype="str", interactive=False)
            gr.Markdown(f"[Artículo de vishing]({ARTICLE})")
            capture = gr.Button("Actualizar el artículo", variant="primary")
            web_status = gr.Textbox(label="Última consulta en directo", interactive=False)
        with gr.Tab("Llamadas"):
            with gr.Row():
                audio = gr.Audio(
                    value=example_audio, sources=["upload", "microphone"], type="filepath",
                    label="Audio de evidencia",
                )
                with gr.Column():
                    gr.Markdown("Selecciona **Audio propio** para grabar con el micrófono o subir un archivo.")
                    transcribe_button = gr.Button("Transcribir con faster-whisper", variant="primary")
                    call_origin = gr.Textbox(value=origin, label="Origen de los segmentos", interactive=False)
            transcript = gr.Dataframe(segment_rows(initial_segments), headers=SEGMENT_HEADERS,
                                      datatype=["str", "number", "number", "str"], interactive=False)
        with gr.Tab("Consulta y revisión"):
            with gr.Row():
                with gr.Column(scale=3):
                    question = gr.Textbox(value=DEFAULT_QUESTION, label="Pregunta al expediente", lines=2)
                    selected = gr.CheckboxGroup(
                        [(f"[{s['id']}] · {s['inicio_s']:g}–{s['fin_s']:g} s", s["id"]) for s in initial_segments],
                        value=[s["id"] for s in initial_segments], label="Segmentos de la llamada",
                    )
                    include_web = gr.Checkbox(label="Añadir los titulares públicos como contexto")
                    ask = gr.Button("Preguntar a Qwen", variant="primary")
                with gr.Column(scale=2):
                    microphone = gr.Audio(sources=["microphone", "upload"], type="filepath",
                                          label="Dictado de la pregunta")
                    dictate = gr.Button("Pasar dictado a texto")
            with gr.Row():
                with gr.Column():
                    answer = gr.Textbox(label="Borrador de Qwen", lines=4, interactive=False)
                    citation_status = gr.Textbox(label="Comprobación de referencias", interactive=False)
                    citations = gr.Dataframe(headers=CITATION_HEADERS, datatype="str", interactive=False)
                    listen = gr.Button("Escuchar el borrador")
                    speech = gr.Audio(label="Lectura con Piper", interactive=False)
                with gr.Column():
                    gr.Markdown("### Señal de Kev\n¿Consta una petición de la contraseña de banca móvil?")
                    with gr.Accordion("Preparar audio propio para Kev", open=False):
                        gr.Markdown("Prepara y revisa el inglés. Conserva una línea por segmento con su ID, por ejemplo `[1]`.")
                        prepare = gr.Button("Preparar texto en inglés")
                        kev_english = gr.Textbox(label="Texto editable para Kev", lines=5)
                    classify = gr.Button("Evaluar esta señal")
                    proposal = gr.Textbox(label="Propuesta de revisión", interactive=False)
                    scores = gr.Dataframe(headers=["Opción", "Puntuación (%)"],
                                          datatype=["str", "number"], interactive=False)
                    kev_origin = gr.Textbox(label="Fuente usada por Kev", interactive=False)
                    with gr.Accordion("Texto en inglés enviado a Kev", open=False):
                        kev_context = gr.Dataframe(headers=SEGMENT_HEADERS,
                                                   datatype=["str", "number", "number", "str"], interactive=False)
        capture.click(refresh_web, outputs=[web_status, latest_web], api_name="actualizar_web")
        load_outputs = [call, transcript, call_origin, selected]
        kev_outputs = [proposal, scores, kev_context, kev_origin, decision]
        result_outputs = [answer, citations, citation_status, speech, *kev_outputs, kev_english]

        def clear_results():
            return "", [], "", None, "", [], [], "", None, ""

        case.input(change_call, case, [audio, *load_outputs], api_name="abrir_llamada").then(
            clear_results, outputs=result_outputs, api_visibility="private",
        )
        gr.on(
            [audio.upload, audio.stop_recording, audio.clear], new_audio, inputs=audio,
            outputs=[case, *load_outputs], api_visibility="private",
        ).then(
            clear_results, outputs=result_outputs, api_visibility="private",
        )
        transcribe_button.click(
            transcribe_call, audio, [case, *load_outputs], concurrency_id="whisper", api_name="transcribir_llamada",
        ).success(clear_results, outputs=result_outputs, api_visibility="private")
        dictate.click(transcribe_question, microphone, question, concurrency_id="whisper", api_name="dictar")
        ask.click(ask_qwen, [question, call, selected, include_web, latest_web],
                  [answer, citations, citation_status], api_name="preguntar").success(
            lambda: None, outputs=speech, api_visibility="private",
        )
        prepare.click(
            prepare_kev_text, [call, audio], kev_english, concurrency_id="whisper", api_name="preparar_kev",
        )
        kev_english.change(
            lambda: ("", [], [], "", None), outputs=kev_outputs, api_visibility="private",
        )
        classify.click(classify_call, [call, kev_english], kev_outputs, api_name="decidir")
        listen.click(speak, answer, speech, api_name="escuchar")
        if extension:
            extension(decision)
        if integracion:
            integracion(call=call, decision=decision, latest_web=latest_web)
    return demo.queue()


def launch(demo):
    demo.launch(
        server_name="127.0.0.1", server_port=int(os.environ.get("AUDIT_GRADIO_PORT", "7860")),
        allowed_paths=[str(AUDIO_DEMO)], inbrowser=False, share=False, max_file_size="20mb", css=CSS,
    )


if __name__ == "__main__":
    launch(build_demo())
