# 15 · Automatización por voz

9 de diciembre, 11:30–12:30. El expediente AUD-2026-017 incorpora una llamada
sintética. Localizaremos el pasaje que contiene un importe y comprobaremos qué
dijo la persona que llamó.

- [Presentación autocontenida](15_automatizacion_por_voz_presentacion.html).
- [Notebook del alumnado](notebook_alumnado.ipynb).
- `recursos/` contiene el WAV común y una inferencia de respaldo vinculada por SHA-256.

## Preparación antes de clase

Instala Python 3.12 de 64 bits. Ejecuta los comandos desde esta carpeta. El primer
arranque descarga el modelo multilingüe `base` en la caché del usuario.

### macOS

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c 'from faster_whisper import WhisperModel; WhisperModel("base", device="cpu", compute_type="int8")'
.venv/bin/python -m jupyterlab
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"
.venv\Scripts\python.exe -m jupyterlab
```

Comprueba que puedes reproducir el WAV en la primera celda y que el cuaderno devuelve
texto en español con marcas temporales. Si falla la carga, selecciona `MODO = "respaldo"`
para continuar con el mismo audio. Las voces del sistema operativo no intervienen
en la práctica. El cuaderno lee el WAV como PCM y pasa las muestras al modelo.
Si el audio de un proyecto viene en otro formato, expórtalo desde tu editor como
WAV mono PCM de 16 bits a 16 kHz.

La transcripción se guarda en **artifacts/CALL-001_transcripcion.json**.

## Procedencia del audio

CALL-001 es una escena ficticia escrita para el curso y sintetizada con Piper antes
de clase. Las voces son `es_ES-davefx-medium` y la hablante F de `es_ES-sharvard-medium`.
Las fichas publican CC0 y CC BY 3.0, respectivamente, para sus conjuntos de entrenamiento.
El segundo conjunto procede del corpus de frases españolas de la Universidad de Edimburgo.
Se han unido los turnos, añadido silencios y convertido el resultado a 16 kHz.

- [Piper](https://github.com/OHF-Voice/piper1-gpl)
- [Ficha de davefx](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/davefx/medium/MODEL_CARD)
- [Ficha de sharvard](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/sharvard/medium/MODEL_CARD)
- [Corpus español](https://datashare.ed.ac.uk/handle/10283/574)
- [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), alternativa de síntesis para preparar audios
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper), motor de transcripción
