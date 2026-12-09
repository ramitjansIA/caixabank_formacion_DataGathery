# 20 · Introducción a los agentes de IA

Jueves 10 de diciembre de 2026, 10:30–12:00. El agente coteja el relato de
CALL-002 con recomendaciones del Banco de España y cambia de artículo al
recibir una segunda pregunta sobre el bloqueo de llamadas.

- [Presentación autocontenida](20_introduccion_agentes_ia_presentacion.html) y [fuente Quarto](presentacion.qmd).
- [Notebook del alumnado](notebook_alumnado.ipynb), con práctica común y retos A/B.

## Preparación

Desde esta carpeta instala las dependencias en el entorno Jupyter del curso.
Usa Python 3.11 o posterior. Si tu entorno se creó con uv y carece de pip, puedes
instalarlas con `uv pip install -r requirements.txt` desde el entorno activado.

```bash
python -m pip install -r requirements.txt
ollama pull qwen3.5:4b
```

Ollama debe estar abierto. Puedes ejecutar `ollama serve` en otra terminal si no
está iniciado y comprobar el modelo con `ollama list`. El notebook usa
`http://127.0.0.1:11434`. Abre el notebook desde la carpeta de la sesión, con
`recursos/` junto a él. Ahí están las transcripciones sintéticas y los extractos.
En el repositorio, `AUDIT_OLLAMA_MODEL` permite elegir otro modelo con *tool calling* y
`AUDIT_OLLAMA_URL` permite cambiar el servidor antes de abrir Jupyter.

La práctica consulta unas páginas del Banco de España mediante sus identificadores
preconfigurados. Si falla la web o se activa `AUDIT_WEB_MODE=respaldo`, se usan
extractos didácticos y se indica su origen en la traza. Ollama debe estar disponible
en ambos modos. `artifacts/traza_agente.json` guarda las llamadas a herramientas,
sus resultados y la comprobación de citas. El cotejo de las afirmaciones se hace
leyendo los pasajes originales.

**Guion docente.** 25 minutos de teoría, 35 de práctica conjunta, 20 para elegir
el reto A o B y 10 de cierre. La copia resuelta vive en `.instructor/`.
