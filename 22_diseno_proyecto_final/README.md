# Diseño del proyecto final

Jueves 10 de diciembre de 2026 · 14:30–15:30

La práctica se hace en Gradio. Procesamos las fuentes y generamos la ficha de CALL-002 desde la aplicación.

- [Presentación autocontenida](22_diseno_proyecto_final_presentacion.html) y [fuente Quarto](presentacion.qmd)
- [Aplicación Gradio](app.py), [criterio de revisión](expediente.py) y [notebook de apoyo](notebook_alumnado.ipynb)

## Arranque antes de clase

1. Activa el entorno de la [sesión de Gradio](../18_interfaces_ia_gradio/README.md). Allí se preparan Whisper, la voz de Piper, el Qwen para contexto directo y sus dependencias. Para instalar las dependencias desde esta carpeta, usa **python -m pip install -r requirements.txt** en ese entorno.
2. Abre Ollama. Los modelos de esta sesión son **bge-m3** y **qwen3.5:4b**. Arranca **servidor_rag.py** desde la [sesión de RAG](../21_introduccion_practica_rag/README.md) y Kev desde la [sesión 17](../17_modelos_decision_ia_generativa/README.md).
3. Desde esta carpeta, ejecuta:

       python app.py

   Abre [la aplicación local](http://127.0.0.1:7875). Si otro proceso usa ese puerto, define **AUDIT_GRADIO_PORT**. Puedes configurar **AUDIT_OLLAMA_URL**, **AUDIT_RAG_URL** y **AUDIT_KEV_URL** antes de iniciar. El generador de RAG usa Ollama por defecto. Para elegir Gemini en la app, configura **GEMINI_API_KEY** en ese entorno y usa fuentes públicas o sintéticas.

## Recorrido común

1. **Evidencias web y Correo.** Actualiza el artículo del Banco de España. Procesa el correo sintético de CALL-002 o carga un **.eml**. Abre el listado de adjuntos y prepara un borrador de seguimiento descargable. Los campos **X-Expediente**, **X-Llamada** y **Message-ID** se usan para la vinculación.
2. **Llamadas y Consulta y revisión.** En CALL-002 puedes ejecutar Kev y preguntar sobre el texto sintético. Selecciona **Audio propio** y graba o sube una muestra sintética para transcribirla con Whisper. Para Kev con audio propio, prepara y revisa el texto en inglés con sus IDs. Puedes escuchar borradores con Piper.
3. **Agente.** Cambia la pregunta y ejecuta el bucle de herramientas. Inspecciona qué consultó y la fuente que devolvió. Si la página pública no está disponible, la herramienta identifica el respaldo didáctico.
4. **RAG.** Ajusta la Query y **Top-k**, y pulsa **Buscar y generar**. Revisa los pasajes que devolvió el Index y el contexto que recibió el generador. La transcripción de la generación procede de la llamada activa.
5. **Expediente final.** Pulsa **Actualizar ficha** para consolidar las salidas. En una llamada nueva puedes asignar los segmentos que respaldan los campos. Descarga el JSON después de comprobar el estado. CALL-002 arranca con su transcripción sintética y se puede completar con el correo de ejemplo y RAG. Para probar Whisper con un WAV preparado, usa el de [CALL-001](../15_automatizacion_por_voz/recursos/CALL-001.wav).

El notebook apoya los retos y permite probar el criterio con datos preparados. El **Reto A** parte de Gradio y compara k = 1 y k = 4 antes de ensayar la cláusula alternativa en Python. El **Reto B** aplica el criterio al proyecto propio.

**Guion docente.** 15 minutos de teoría, 20 de práctica conjunta, 20 para A o B y 5 de cierre. La solución de ambos retos está en **.instructor/22_diseno_proyecto_final/**.

Para volver a generar el HTML, ejecuta **quarto render presentacion.qmd** desde esta carpeta.
