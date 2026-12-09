# 14 · Automatización Web II

Una publicación ha dejado de aparecer en el Observatorio. En esta sesión reutilizamos el
JSON de Automatización Web I y lo comparamos con una segunda versión simulada del índice.
Los cambios sirven para la práctica y no describen cambios del portal oficial.

Material para la sesión:

- `notebook_alumnado.ipynb`: parte conjunta y casos A/B.
- `presentacion.qmd`: fuente Quarto.
- `14_automatizacion_web_ii_presentacion.html`: presentación autocontenida.
- `recursos/`: imágenes y archivos auxiliares cuando sean necesarios.

Las soluciones docentes se mantendrán bajo `.instructor/`, excluidas de Git.
El reto A amplía el Observatorio y el reto B incorpora seguimiento de cambios al proyecto
propio del estudiante. El histórico común se guarda en `artifacts/`.

## Guion de aula · 9 de diciembre, 10:00–11:00

| Minuto | Actividad | Punto de llegada |
|---|---|---|
| 0–10 | Presentación. Pregunta de apertura, alcance, cobertura e identidad. | El grupo puede explicar qué permite afirmar una ausencia. |
| 10–20 | Notebook, secciones 1–2. Cargar el JSON y extraer el HTML. | Ambos lotes quedan validados. |
| 20–30 | Sección 3. Comparar por URL y leer la tabla. | El grupo localiza el alta, el cambio y la ausencia. |
| 30–40 | Secciones 4–5. Mostrar una captura parcial y guardar el histórico. | Se abre el JSON generado y se localizan las referencias a las capturas. |
| 40–55 | Elegir A o B. | A documenta una diferencia y una comprobación. B fija fuente, alcance y clave de su proyecto y prepara la comparación. |
| 55–60 | Puesta en común y conexión con Automatización por voz. | Cada estudiante explica qué puede concluir y qué queda por comprobar. |

Para ajustar el ritmo, resume las diapositivas de huellas y persistencia al pasar a la
sección 5. Si faltan minutos, la demostración de rechazo por alcance distinto queda
para repaso. En A, el CSV completo puede terminarse después. En B, la implementación
del adaptador y del histórico continúa en el proyecto si requiere preparar datos.
