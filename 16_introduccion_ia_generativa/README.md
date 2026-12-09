# 16 · Introducción a la IA Generativa

**30 min** · 22 min de teoría, 5 min de notebook conjunto y 3 min de cierre. Extraemos un dato de una llamada sintética y comprobamos el segmento citado antes de incorporarlo al borrador de auditoría. Los retos A y B se continúan después del bloque.

- [Presentación autocontenida](16_introduccion_ia_generativa_presentacion.html) y [fuente Quarto](presentacion.qmd).
- [Notebook del alumnado](notebook_alumnado.ipynb).
- El notebook resuelto del docente se guarda en la carpeta local ignorada `.instructor/16_introduccion_ia_generativa/`.

## Preparación antes de clase

Desde esta carpeta, usa Python 3.12 en un entorno virtual. En macOS o Linux, ejecuta:

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
~~~

En Windows PowerShell, ejecuta:

~~~powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
~~~

Instala las dependencias y descarga el modelo común.

~~~bash
python -m pip install -r requirements.txt
hf download Qwen/Qwen2.5-1.5B-Instruct --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --include "*.json" --include "*.safetensors" --include "merges.txt" --include "*.jinja"
python -m jupyterlab notebook_alumnado.ipynb
~~~

Elige el kernel de este entorno. El notebook genera en local y busca los pesos en la caché de Hugging Face. Necesitas conexión para la instalación y la descarga inicial. Tras prepararlas, puedes ejecutar la consulta sin conexión. El notebook usa CUDA si PyTorch lo detecta y CPU en los demás casos. En Apple Silicon, puedes probar MPS definiendo `AUDIT_HF_DEVICE=mps` antes de abrir Jupyter. Para una GPU NVIDIA cuyo entorno de PyTorch aún no reconozca CUDA, usa el instalador indicado en la [guía de PyTorch](https://pytorch.org/get-started/locally/).

### Opción ligera para CPU

Si prefieres usar el modelo de 0,5B, descarga este modelo en lugar del anterior.

~~~bash
hf download Qwen/Qwen2.5-0.5B-Instruct --revision 7ae557604adf67be50417f59c2c2f167def9a775 --include "*.json" --include "*.safetensors" --include "merges.txt" --include "*.jinja"
~~~

Antes de lanzar JupyterLab, selecciona el modelo en la misma terminal. En macOS o Linux, escribe:

~~~bash
export AUDIT_HF_MODEL=Qwen/Qwen2.5-0.5B-Instruct
~~~

En Windows PowerShell, escribe:

~~~powershell
$env:AUDIT_HF_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
~~~

Si necesitas forzar el uso de CPU, define también la variable de entorno `AUDIT_HF_DEVICE=cpu` antes de abrir Jupyter.

## Visualizaciones del notebook

Verás un mapa de color con ocho coordenadas reales del embedding de cada token y
un gráfico con las probabilidades de los cinco candidatos a continuar «No confirmé la oper».
Se generan con el modelo activo, sin instalar librerías de gráficos.

### Opciones para comparar después de clase

Para comparar las variantes de 0,5B y 1,5B, ejecuta el mismo notebook con cada modelo
por separado, usando el mismo prefijo y dispositivo. En el caso común, compara también si recuperan el correo mencionado y citan el segmento 4. Si cambias de modelo, reinicia
Jupyter con el valor correspondiente de `AUDIT_HF_MODEL` antes de volver a ejecutar.

| Modelo | Uso |
|---|---|
| [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) | Opción ligera para CPU y entradas breves. |
| [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) | Modelo de la parte conjunta. |
| [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | Opción intermedia para contrastar la fidelidad al mismo texto. |
| [Qwen3-8B-GGUF](https://huggingface.co/Qwen/Qwen3-8B-GGUF) | Ampliación con [llama.cpp](https://github.com/ggml-org/llama.cpp). La variante Q4_K_M ocupa 5,03 GB en disco. La memoria disponible debe cubrir además la caché de atención y el motor. |

En esta sesión la ruta es **notebook → Transformers → Qwen local**. Más adelante el router Python permitirá elegir el destino de la petición. El destino local servirá un modelo con Ollama o llama.cpp. El destino remoto llamará a Gemini con su propia clave de API.

El borrador se genera en `artifacts/CALL-001_borrador_ia.json`. Si te falta la transcripción local de Voz, el notebook lee el respaldo distribuido con aquella sesión.

## Preparación docente

Antes de entrar, ejecuta una consulta completa con los pesos ya descargados. Para una demostración de contingencia con un modelo disponible en tu Ollama, usa el mismo contenido y la misma petición de la parte común en ese entorno. La parte de auditoría consiste en cotejar las citas y separar lo que declaró la persona del estado de la operación.
