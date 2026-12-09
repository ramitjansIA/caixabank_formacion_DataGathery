# Proyecto Final Integrador

Jueves 10 de diciembre de 2026 · 16:00–17:30

Dos ficheros sintéticos recogen devoluciones de comisiones aprobadas y abonos registrados. El agente consulta el procedimiento ficticio PROC-COM v2.0 y llama al cruce en Python. La persona auditora abre las filas, elige qué observaciones quiere llevar al cierre y genera dos documentos desde la misma revisión.

- [Presentación autocontenida](23_proyecto_final_integrador_presentacion.html) y [fuente Quarto](presentacion.qmd)
- [Aplicación Gradio](app.py) y [notebook para el taller](notebook_alumnado.ipynb)
- [Aprobaciones](recursos/aprobaciones.xlsx), [abonos](recursos/abonos.xlsx) y [corpus sintético](recursos/procedimientos.json)

## Arranque antes de clase

Desde esta carpeta y con el entorno del curso activo:

    python -m pip install -r requirements.txt
    ollama pull bge-m3
    ollama pull qwen3.5:4b

Abre Ollama. Desde la carpeta de la sesión de RAG, inicia el servidor con el corpus del caso final:

    python servidor_rag.py --corpus ../23_proyecto_final_integrador/recursos/procedimientos.json --port 8012

Vuelve a esta carpeta y ejecuta:

    python app.py

Abre [Gradio en local](http://127.0.0.1:7876). Los puertos se pueden ajustar con **AUDIT_FINAL_RAG_URL** y **AUDIT_GRADIO_PORT**. El agente usa **AUDIT_OLLAMA_MODEL** y **AUDIT_OLLAMA_URL** si se definen. En ausencia de Ollama o del servidor RAG, **Conciliar con Python** permite completar el cruce y generar la entrega.

## Recorrido

1. Ejecuta el agente con los ficheros de ejemplo y revisa la traza de las dos herramientas. Puedes cargar ficheros sintéticos propios que respeten las hojas y columnas del ejemplo. Los identificadores son únicos dentro de cada fuente y los importes son valores en euros.
2. Coteja DEV-001 en la tabla. El aprobado de 45 € y el abono de 30 € dejan una diferencia de 15 €. En DEV-002, coteja ambos abonos antes de concluir si hay un duplicado. Un abono sin vincular aparece en su propia tabla.
3. En **Revisión y entrega**, elige observaciones y escribe una nota breve de siguiente paso. Descarga el papel de trabajo y la presentación. El Excel conserva todo el cruce y sus filas de origen. La segunda diapositiva muestra hasta cuatro observaciones seleccionadas y remite al Excel para las restantes.
4. Abre ambos archivos. Sigue una cifra a su fila de origen. El papel de trabajo enlaza el resumen con el detalle y muestra las fórmulas de importes. Para incorporar cambios en las fuentes a todas las salidas, vuelve a ejecutar el cruce y la exportación.

**Guion docente.** 10 minutos de presentación, 20 de práctica conjunta, 40 para terminar los proyectos y 20 de ágora y dudas. Los documentos de la demostración se generan desde Gradio. El notebook permite reproducir las salidas con Python y acompaña el trabajo en el proyecto propio.
