# 17 · Modelos de decisión de IA Generativa

**60 min** · 15 de teoría, 25 de notebook conjunto, 15 de reto y 5 de cierre.

- [Presentación autocontenida](17_modelos_decision_ia_generativa_presentacion.html) y [fuente Quarto](presentacion.qmd).
- [Notebook del alumnado](notebook_alumnado.ipynb).
- La copia resuelta del docente está en la carpeta local ignorada .instructor/17_modelos_decision_ia_generativa/.

## Preparación antes de clase

Usa Python 3.12 para el notebook y reutiliza las dependencias de Introducción a la IA Generativa.
Kev tiene su propio entorno, con la versión de Python y las dependencias del repositorio
de Kev. Los dos procesos se comunican por HTTP en tu equipo.

### Terminal 1 · Preparar y arrancar Kev

Desde una carpeta de trabajo, instala [Git](https://git-scm.com/) y [uv](https://docs.astral.sh/uv/)
si aún no los tienes. Con conexión, ejecuta:

~~~bash
git clone https://github.com/jaredpalmer/kev.git
cd kev
git checkout 0588f85f17efe63b02b759afce26e2a40e5fad52
uv sync --locked --extra serve --no-dev
uv run --locked --extra serve --no-dev python -m kev.serve --run jaredpalmer/kev-0.8b@9a45d25eb2ab761841196625383fa1dff0e56c1e --device auto --port 8008
~~~

El primer arranque descarga los pesos base y el adaptador de Hugging Face.
En los siguientes arranques, ejecuta `uv run` desde la carpeta que clonaste de Kev.
Cuando aparezca `Uvicorn running on http://127.0.0.1:8008`, deja esa terminal abierta
y comprueba desde otra terminal que el modelo responde.

~~~bash
curl http://127.0.0.1:8008/v1/models
~~~

En PowerShell puedes usar `curl.exe`. La respuesta debe incluir `kev-0.8b`.
Si la conexión falla, revisa el mensaje de la terminal de Kev y confirma que
Jupyter se ejecuta en el mismo equipo. Con los modelos ya descargados, puedes
definir `HF_HUB_OFFLINE=1` en la terminal de Kev antes de arrancarlo para cargar
los pesos desde la caché sin consultar Hugging Face.
En Apple Silicon, Kev selecciona MLX si tiene acceso a Metal. En la terminal
verás «on mps via mlx». En un equipo con GPU NVIDIA, la detección automática
puede seleccionar CUDA. Para repetir la medición por CPU, reinicia el servidor
con **--device cpu** en el mismo comando.

### Terminal 2 · Preparar y abrir el notebook

Activa el entorno de Python 3.12 de Introducción a la IA Generativa. Si necesitas
crear uno desde esta carpeta, usa **uv venv --python 3.12 .venv** y actívalo
con **source .venv/bin/activate** en macOS o Linux, o **.venv\Scripts\Activate.ps1**
en Windows PowerShell. Ejecuta las instrucciones en el entorno activado.

~~~bash
python -m pip install -r requirements.txt
hf download Qwen/Qwen2.5-0.5B-Instruct --revision 7ae557604adf67be50417f59c2c2f167def9a775 --include "*.json" --include "*.safetensors" --include "merges.txt" --include "*.jinja"
python -m jupyterlab notebook_alumnado.ipynb
~~~

En Jupyter selecciona el kernel del entorno que tiene PyTorch y Transformers. El
notebook busca Kev en http://127.0.0.1:8008. Si usas otro puerto, define AUDIT_KEV_URL
en la terminal que lanza Jupyter. Con ambos modelos ya descargados, la práctica se
puede ejecutar sin conexión.

## Casos y resultados

Kev-0.8B documenta el inglés. En la prueba local, la formulación final distinguió los dos casos de aula. CALL-001 usa una traducción didáctica del respaldo de
la sesión de Voz y conserva los IDs y los intervalos. CALL-002 es una transcripción
sintética en inglés. El código guarda las puntuaciones, la regla, los fragmentos
cotejados y la comparación de latencias en artifacts/CALL_senales_revision.json.
