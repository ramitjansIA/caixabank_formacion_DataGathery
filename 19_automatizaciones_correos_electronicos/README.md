# 19 · Automatizaciones de correos electrónicos

Jueves 10 de diciembre de 2026, 08:30–10:00. Incorporamos al expediente
`AUD-2026-017` el correo que la persona menciona en el segmento 4 de CALL-001.

- [Presentación autocontenida](19_automatizaciones_correos_electronicos_presentacion.html) y [fuente Quarto](presentacion.qmd).
- [Notebook del alumnado](notebook_alumnado.ipynb).
- [Buzón sintético](recursos/buzon/) y [respuesta para el reto A](recursos/reto_a/04_respuesta.eml).

## Preparación

Abre el notebook con el entorno Jupyter del curso y Python 3.11 o posterior.
La parte común utiliza la biblioteca estándar y la salida HTML de IPython.
Los correos y adjuntos se leen de la carpeta de recursos. El ejercicio se puede
ejecutar sin conexión, servicios locales ni credenciales.

## Recorrido

1. Localiza entre los correos el seguimiento de CALL-001. El CSV aporta la
   hora declarada de la llamada, y la cabecera Date indica la fecha del correo.
2. Clasifica los mensajes y comprueba las razones de cada estado.
3. Vuelve a ejecutar el guardado y comprueba que la segunda pasada escriba cero
   archivos. Consulta el índice `artifacts/evidencias_correo.json`.
4. Inspecciona el borrador local en `artifacts/borradores/`. El notebook muestra
   destinatario, mensaje al que responde y texto.

**90 minutos** · 20 de teoría, 35 de práctica conjunta, 25 para elegir el reto A
o B y 10 de cierre. La copia resuelta se conserva en `.instructor/`. La carpeta
`artifacts/` se excluye de Git.
