# 18 · Interfaces de IA con Gradio

9 de diciembre, 16:00–17:30. Vamos a abrir el expediente `AUD-2026-017`, consultar sus
evidencias y comprobar qué sostiene una propuesta de revisión. La práctica común vive
en [app.py](app.py) y se ejecuta en el navegador.

- [Presentación autocontenida](18_interfaces_ia_gradio_presentacion.html) y [fuente Quarto](presentacion.qmd).

## Preparación antes de clase

Abre el repositorio completo del curso. La app lee los recursos de Web II, Voz y Kev.
Desde `18_interfaces_ia_gradio`, crea un entorno con Python 3.12 y actívalo.
Si el entorno de la sesión 16 ya tiene Python 3.12, también puedes reutilizarlo.
Si tienes activo el entorno general del curso, activa primero el de esta sesión.
Puedes verificarlo con `python -c "import sys; print(sys.executable)"`. Si estás
usando el entorno nuevo, la ruta debe incluir `18_interfaces_ia_gradio/.venv`.

| Sistema | Crear | Activar |
|---|---|---|
| macOS y Linux | `python3.12 -m venv .venv` | `source .venv/bin/activate` |
| Windows PowerShell | `py -3.12 -m venv .venv` | `.venv\Scripts\Activate.ps1` |

Con conexión, ejecuta una vez:

```bash
python -m pip install -r requirements.txt
python -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"
hf download Qwen/Qwen2.5-1.5B-Instruct --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --include "*.json" --include "*.safetensors" --include "merges.txt" --include "*.jinja"
python -m piper_tts.download_voices --data-dir models es_ES-davefx-medium
```

Si Python muestra `ModuleNotFoundError` para `gradio` o `piper_tts`, instala
`requirements.txt` con el mismo intérprete que vas a usar para ejecutar `app.py`.

La app busca los modelos en la caché y la voz de Piper en `models/`. Si la voz
está en otra carpeta, define `AUDIT_PIPER_MODEL` con la ruta al archivo `.onnx`.
Su configuración `.onnx.json` debe estar junto a él.

En **otra terminal**, arranca Kev desde su propio repositorio siguiendo la
[preparación de la sesión 17](../17_modelos_decision_ia_generativa/README.md).
La app consulta `http://127.0.0.1:8008`. Si cambias el puerto de Kev, define
`AUDIT_KEV_URL` en la terminal que lanza Gradio.

Desde `18_interfaces_ia_gradio`, con tu entorno activo:

```bash
python app.py
```

Abre `http://127.0.0.1:7860`. La interfaz escucha en tu equipo. Si el puerto está
ocupado, define `AUDIT_GRADIO_PORT` con otro puerto antes de arrancar la app.
Usaremos datos públicos y casos sintéticos.

## Recorrido común

1. **Evidencias web.** Lee las alertas guardadas y abre el histórico simulado
   de Web II. Pulsa **Actualizar el artículo** para consultar la misma página de
   vishing de Web I. La app comprueba `robots.txt` y guarda título, URL, fecha y
   hash del HTML en `artifacts/captura_bde.json`. En el siguiente intento compara el
   título. Si falla la red o la fuente, puedes seguir con las evidencias guardadas.
2. **Llamadas.** Escucha el WAV de CALL-001 y localiza el segmento donde se
   menciona el correo. Pulsa **Transcribir con faster-whisper** y compara sus
   marcas de tiempo con el respaldo. Los identificadores pertenecen a cada
transcripción. Para grabar en directo, selecciona **Audio propio**, pulsa el icono
del micrófono y concede permiso al navegador. Pulsa **Grabar**, detén la grabación,
escúchala y pulsa **Transcribir con faster-whisper**. Puedes elegir los segmentos
de esa grabación para consultar a Qwen. Selecciona de nuevo CALL-001 para recuperar
el respaldo; CALL-002 tiene texto sintético en inglés.
3. **Consulta y revisión.** Empieza con «¿Qué dice la persona que envió después
   de la llamada?». Pregunta a Qwen, verifica las referencias y escucha el
   borrador. Puedes grabar la pregunta con el micrófono o subir una grabación
   breve. Corrige el dictado en el campo de texto antes de enviarlo. Si retiras el
   segmento sobre el correo, comprueba cómo cambia la respuesta. En el ensayo,
   Qwen citó una fila existente sobre la operación y la interpretó como un
   mensaje de confirmación. Usa ese ejemplo para cotejar la afirmación con el
   texto de la fila.
4. **Decisión.** Evalúa con Kev la señal de petición de contraseña en CALL-001 y
   CALL-002 con los textos en inglés de la sesión 17. Para usar tu grabación,
   transcríbela y abre **Preparar audio propio para Kev**. Pulsa **Preparar texto
   en inglés**. faster-whisper traduce cada tramo de audio al inglés o copia los
   segmentos si detectó inglés. Coteja y corrige el borrador manteniendo una línea
   por segmento, con su ID entre corchetes. Pulsa **Evaluar esta señal** y abre
   **Texto en inglés enviado a Kev** para ver el texto exacto que evaluó el modelo.
   Python propone una acción y el auditor coteja la evidencia original.

La primera consulta carga Qwen, faster-whisper o Piper, según el botón utilizado.
Prepara los tres modelos y Kev antes de la sesión. La app reutiliza los modelos
cargados mientras sigue abierta.

En los 35 minutos de práctica guiada, dedica 5 a arrancar y leer el estado,
7 a la captura, 8 a la transcripción y 15 a la consulta, la decisión y el audio.

## Elige el reto A o B

**A · Registra una revisión del caso común.** Añade un control para elegir un
segmento, indicar si aceptas la propuesta de Kev o pides más evidencia y descargar
el registro en JSON. En clase, registra una revisión de CALL-001.

<details>
<summary>Ayuda y esqueleto</summary>

- Usa el estado `decision` junto al segmento elegido y el resultado de la
  revisión. El estado contiene la propuesta y los tramos que realmente se enviaron a Kev.
- Empieza comprobando que hay una propuesta y que el identificador aparece en ese
  texto. Guarda el caso, el fragmento, su origen, el resultado y la fecha UTC.
- Conecta un botón a una función que devuelva la ruta del JSON a un `gr.File`.

```python
def registrar_revision(decision, segmento, resultado):
    # Recupera el texto que sirvió de entrada a Kev.
    # Comprueba el segmento y completa el registro.
    # Devuelve la ruta del JSON escrito.
    ...
```

</details>

**B · Adapta la app a tu proyecto.** Conecta una evidencia propia y diseña una
pregunta de decisión con opciones comprobables. Prueba un caso claro y uno
ambiguo, coteja ambos con el texto y aplica una regla explícita. El avance de
aula es que tu interfaz muestre la pregunta, las puntuaciones y el fragmento
revisado de un caso.

## Cierre y checkpoint con Git

Desde tu repositorio de proyecto, revisa el diff y añade tu código y los recursos
compartibles. Las salidas locales y las voces descargadas se excluyen por defecto.

```bash
git status --short
git diff
git add -- ruta/a/app.py ruta/a/tus/recursos
git diff --cached --stat
git commit -m "Añade la interfaz de revisión del expediente"
git push -u origin HEAD
```

Las soluciones docentes están bajo `.instructor/`.

## Referencias

- [Gradio Blocks](https://gradio.app/docs/gradio/blocks) y [Audio](https://gradio.app/docs/gradio/audio).
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper).
- [Piper](https://github.com/OHF-Voice/piper1-gpl) y [ficha de la voz davefx](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/davefx/medium/MODEL_CARD).
