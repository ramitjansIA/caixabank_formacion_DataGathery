# Introducción práctica al RAG

Jueves 10 de diciembre de 2026 · 12:30–13:30

En CALL-002, una persona declara que alguien le pidió la contraseña de banca móvil por teléfono. Consultaremos el consejo público del Banco de España y los campos de registro que exige el procedimiento ficticio del caso. Haremos una llamada breve con contexto preparado por ID. Después recorreremos **Chunking, Index, Retrieval y Generation** en RAG con la misma pregunta y el mismo modelo.

- [Presentación HTML](21_introduccion_practica_rag_presentacion.html) y [fuente Quarto](presentacion.qmd)
- [Notebook del alumnado](notebook_alumnado.ipynb)
- [Corpus de ejemplo](recursos/corpus.json), [servidor de Retrieval](servidor_rag.py) y [router de Generation](router_llm.py)

## Preparación

Instala [Ollama](https://ollama.com/download) y abre su aplicación. En una instalación de terminal, arranca **ollama serve** si el servicio aún no está activo. Descarga los modelos una vez, con conexión.

    ollama pull bge-m3
    ollama pull qwen3.5:4b

Activa el entorno Python que uses en el notebook. Si usas uv, ejecuta **uv sync** desde la raíz y selecciona su kernel Python al abrir el notebook. Desde esta carpeta, inicia el servidor y deja esa terminal abierta.

    python servidor_rag.py

El servidor expone **http://127.0.0.1:8011/health**, **/context** y **/retrieve**. Al arrancar, genera los Embeddings de los nueve pasajes con BGE-M3. Abre **notebook_alumnado.ipynb** en Jupyter o VS Code y ejecuta la parte común por orden. La primera llamada a Qwen puede tardar mientras se carga el modelo.

### Elegir Gemini para Generation

Define **GEMINI_API_KEY** en el entorno que inicia el kernel y cambia **PROVEEDOR** a **"gemini"** en la primera celda de código. Usa el mismo proveedor para toda la comparación. El valor por defecto de **AUDIT_GEMINI_MODEL** es **gemini-3.5-flash**. Si utilizas Gemini, Ollama sigue calculando los Embeddings con BGE-M3 y puedes omitir la descarga de Qwen.

El router vive en el cliente. Envía a Gemini la pregunta y los pasajes. Usa datos públicos o sintéticos con esa API.

### Usar otro corpus o puerto

    python servidor_rag.py --corpus ruta/al/corpus.json --port 8012

Si el puerto es distinto, configura **AUDIT_RAG_URL** en el entorno del kernel o usa la URL nueva al consultar la API desde el reto. **AUDIT_OLLAMA_URL** configura la conexión a Ollama en el servidor y en el cliente. **AUDIT_EMBED_MODEL** se configura al iniciar el servidor y **AUDIT_OLLAMA_MODEL** en el cliente.

La práctica escribe **artifacts/respuesta_rag.json** con los pasajes, las citas y la respuesta de cada ruta. El corpus usa extractos didácticos de publicaciones públicas y textos sintéticos del curso. Los campos de PROC-VISHING v2.0 son ficticios.

## Renderizar la presentación

    quarto render presentacion.qmd
