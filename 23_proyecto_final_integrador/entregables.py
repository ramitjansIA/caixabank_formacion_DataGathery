"""Documentos editables a partir de la conciliación y la selección humana."""
from pathlib import Path

import xlsxwriter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from conciliacion import euros, observacion, referencias, resumen

AZUL = "#123548"
VERDE = "#08797B"
GRIS = "#E8F0F3"

def crear_excel(ruta, aprobaciones, abonos, resultados, sueltos, seleccion, nota):
    valores = resumen(resultados, sueltos, seleccion)
    with xlsxwriter.Workbook(ruta, {"strings_to_formulas": False, "strings_to_urls": False}) as w:
        control, detalle, pendientes, fuente_a, fuente_b = [
            w.add_worksheet(n) for n in ("Resumen", "Conciliación", "Abonos sin vínculo", "Aprobaciones", "Abonos")
        ]
        titulo = w.add_format({"bold": True, "font_size": 22, "font_color": AZUL})
        cantidad = w.add_format({"num_format": '#,##0.00 "€";[Red]-#,##0.00 "€"'})
        bloque = w.add_format({"text_wrap": True, "valign": "vcenter", "bg_color": GRIS})
        alerta = w.add_format({"bg_color": "#FDE9BE", "font_color": "#614415"})
        enlace = w.add_format({"font_color": VERDE, "underline": 1, "text_wrap": True, "valign": "vcenter"})
        cab = w.add_format({"bg_color": AZUL, "font_color": "white", "bold": True})

        def tabla(hoja, cabeceras, widths, total):
            for i, width in enumerate(widths):
                hoja.set_column(i, i, width)
            hoja.freeze_panes(1, 1)
            if total:
                hoja.add_table(0, 0, total, len(cabeceras)-1, {
                    "columns": [{"header": c} for c in cabeceras], "style": "Table Style Medium 2",
                })
            else:
                hoja.write_row(0, 0, cabeceras, cab)

        for s in w.worksheets():
            s.hide_gridlines(2)
            s.set_zoom(90)
            s.set_paper(9)
            s.set_landscape()
            s.fit_to_pages(1, 0)
            s.set_margins(.28, .28, .4, .4)
        control.print_area("A1:E26")
        for hoja in (detalle, pendientes, fuente_a, fuente_b):
            hoja.repeat_rows(0)
        control.set_column("A:A", 43)
        control.set_column("B:B", 19)
        control.set_column("C:E", 15)
        control.merge_range("A1:E2", "Devoluciones de comisiones", titulo)
        control.merge_range("A3:E3", "Caso sintético · PROC-COM v2.0 · Corte de los datos aportados")
        ult = 1 + len(resultados)
        u_abonos = max(2, max((a["fila"] for a in abonos), default=2))
        u_sueltos = max(2, 1 + len(sueltos))
        datos = [
            ("Devoluciones aprobadas", f"COUNTA('Conciliación'!A2:A{ult})", "aprobaciones", False),
            ("Cuadran en los datos", f'COUNTIF(\'Conciliación\'!E2:E{ult},"Cuadra en los datos")', "cuadran", False),
            ("Aprobaciones con señales para revisar", "B5-B6", "diferencias", False),
            ("Abonos sin vínculo", f"COUNTA('Abonos sin vínculo'!A2:A{u_sueltos})", "sin_vinculo", False),
            ("Importe aprobado", f"SUM('Conciliación'!B2:B{ult})", "aprobado", True),
            ("Abonos vinculados", f"SUM('Conciliación'!C2:C{ult})", "abonado", True),
            ("Pendiente bruto según los datos", f'SUMIF(\'Conciliación\'!D2:D{ult},">0")', "pendiente", True),
            ("Exceso bruto según los datos", f'-SUMIF(\'Conciliación\'!D2:D{ult},"<0")', "exceso", True),
            ("Importe de abonos sin vínculo", f"SUM('Abonos sin vínculo'!C2:C{u_sueltos})", "importe_sin_vinculo", True),
            ("Observaciones seleccionadas", f'COUNTIF(\'Conciliación\'!F2:F{ult},"Sí")+COUNTIF(\'Abonos sin vínculo\'!E2:E{u_sueltos},"Sí")', "seleccionados", False),
        ]
        for n, (etiqueta, formula, clave, moneda) in enumerate(datos, 4):
            control.write(n, 0, etiqueta)
            control.write_formula(n, 1, "=" + formula, cantidad if moneda else None,
                                  valores[clave] / 100 if moneda else valores[clave])
        control.merge_range("A16:E16", "Nota de revisión", cab)
        control.merge_range("A17:E20", nota or "Sin nota registrada.", bloque)
        control.merge_range("A22:E24", "Pendiente y exceso se presentan por separado. Los abonos sin vínculo se muestran en su propia hoja. Regenera la entrega tras cambiar los ficheros o la selección de cierre.", bloque)
        control.write_url("A26", "internal:'Conciliación'!A1", string="Abrir conciliación")
        control.write_url("B26", "internal:'Abonos sin vínculo'!A1", string="Abrir sin vínculo")

        tabla(detalle, ["Devolución", "Aprobado (€)", "Vinculado (€)", "Diferencia (€)", "Señal", "En cierre", "Filas de origen"],
              [17, 15, 15, 15, 34, 12, 49], len(resultados))
        rango_ref = "Abonos!B$2:B$" + str(u_abonos)
        rango_importe = "Abonos!D$2:D$" + str(u_abonos)
        for i, r in enumerate(resultados, 1):
            detalle.write(i, 0, r["id"])
            detalle.write_formula(i, 1, f"='Aprobaciones'!C{r['fila']}", cantidad, r["cent"]/100)
            detalle.write_formula(i, 2, f"=SUMIF({rango_ref},A{i+1},{rango_importe})", cantidad, r["abonado"]/100)
            detalle.write_formula(i, 3, f"=ROUND(B{i+1}-C{i+1},2)", cantidad, r["diferencia"]/100)
            detalle.write_row(i, 4, [observacion(r), "Sí" if ("DEV", r["id"]) in seleccion else "—"])
            refs = referencias(r).split(", ")
            texto = ", ".join(refs[:4])
            if len(refs) > 4:
                texto += f" y {len(refs)-4} más (filtra Abonos por referencia)"
            detalle.set_row(i, 30)
            detalle.write_url(i, 6, f"internal:'Aprobaciones'!A{r['fila']}", enlace, string=texto)
        detalle.conditional_format(1, 3, len(resultados), 3, {"type": "cell", "criteria": "!=", "value": 0, "format": alerta})
        tabla(pendientes, ["Abono", "Referencia aportada", "Importe (€)", "Señal", "En cierre", "Fila de origen"],
              [16, 23, 16, 29, 13, 23], len(sueltos))
        for i, r in enumerate(sueltos, 1):
            pendientes.write_row(i, 0, [r["id"], r["referencia"]])
            pendientes.write_formula(i, 2, f"=Abonos!D{r['fila']}", cantidad, r["cent"]/100)
            pendientes.write_row(i, 3, [observacion(r), "Sí" if ("AB", r["id"]) in seleccion else "—"])
            pendientes.write_url(i, 5, f"internal:'Abonos'!A{r['fila']}", string=referencias(r))
        for hoja, filas, cabeceras in (
            (fuente_a, aprobaciones, ["id_devolucion", "fecha_aprobacion", "importe_eur"]),
            (fuente_b, abonos, ["id_abono", "referencia", "fecha_abono", "importe_eur"]),
        ):
            tabla(hoja, cabeceras, [19, 23, 23, 16][:len(cabeceras)], max((r["fila"]-1 for r in filas), default=0))
            for r in filas:
                atributos = [r["id"], r["fecha"]] if hoja is fuente_a else [r["id"], r["referencia"], r["fecha"]]
                hoja.write_row(r["fila"]-1, 0, atributos)
                hoja.write_number(r["fila"]-1, len(atributos), r["cent"]/100, cantidad)

def caja(slide, x, y, ancho, alto, texto, *, size=18, color=AZUL, bold=False, fondo=None):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(ancho), Inches(alto))
    if fondo:
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(fondo[1:])
    frame = shape.text_frame
    frame.word_wrap = True
    frame.margin_left = Inches(.13)
    frame.margin_right = Inches(.13)
    frame.margin_top = Inches(.09)
    frame.text = texto
    for p in frame.paragraphs:
        p.font.name = "Arial"
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = RGBColor.from_string(color[1:])

def crear_powerpoint(ruta, resultados, sueltos, seleccion, nota):
    datos = resumen(resultados, sueltos, seleccion)
    ppt = Presentation()
    ppt.slide_width, ppt.slide_height = Inches(13.333), Inches(7.5)

    def pagina(titulo, numero):
        s = ppt.slides.add_slide(ppt.slide_layouts[6])
        caja(s, .55, .4, 12.2, .4, "AUDITORÍA DE OPERACIONES  /  CASO SINTÉTICO", size=12, color=VERDE, bold=True)
        caja(s, .55, .9, 12.2, .76, titulo, size=34, bold=True)
        caja(s, .55, 7.07, 12.1, .30, f"PROC-COM v2.0  ·  Papel de trabajo Excel  ·  {numero}", size=10, color=VERDE)
        return s

    s = pagina("Conciliación de devoluciones de comisiones", 1)
    caja(s, .55, 1.77, 12.2, .63, "Alcance · Aprobaciones y abonos de los ficheros aportados", size=20)
    for i, (n, etiqueta) in enumerate([
        (datos["aprobaciones"], "Devoluciones aprobadas"), (datos["cuadran"], "Cuadran en los datos"),
        (datos["diferencias"], "Aprobaciones con señales"), (datos["sin_vinculo"], "Abonos sin vínculo"),
    ]):
        x = .65 + 3.03 * i
        caja(s, x, 2.67, 2.82, 1.65, "", fondo=GRIS)
        caja(s, x+.1, 2.79, 2.62, .78, str(n), size=34, bold=True)
        caja(s, x+.1, 3.56, 2.58, .54, etiqueta, size=14)
    caja(s, .65, 4.77, 11.9, 1.16,
         f"Aprobado {euros(datos['aprobado'])}     ·     Abonado y vinculado {euros(datos['abonado'])}", size=20)
    caja(s, .65, 5.79, 11.9, .53, "Cruce por referencia exacta y suma de abonos en céntimos.", size=15, color=VERDE)

    s = pagina("Observaciones para la reunión de cierre", 2)
    filas = [r for clase, lista in (("DEV", resultados), ("AB", sueltos)) for r in lista if (clase, r["id"]) in seleccion]
    if filas:
        for i, r in enumerate(filas[:4]):
            y = 1.83 + i * 1.08
            importe = f"Diferencia {euros(r['diferencia'])}" if "diferencia" in r else f"Importe {euros(r['cent'])}"
            caja(s, .66, y, 3.0, .92, f"{r['id']}\n{importe}", size=15, bold=True, fondo=GRIS)
            caja(s, 3.82, y, 8.67, .42, observacion(r), size=16, bold=True)
            refs = referencias(r).split(", ")
            caja(s, 3.82, y+.42, 8.67, .45, ", ".join(refs[:4]) + (" · Más filas en Excel" if len(refs) > 4 else ""), size=13, color=VERDE)
        if len(filas) > 4:
            caja(s, .67, 6.27, 11.9, .44, f"{len(filas)-4} observaciones adicionales en Excel, columna «En cierre».", size=14)
    else:
        caja(s, .66, 2.15, 11.9, .8, "La persona revisora no seleccionó observaciones para este resumen.", size=20)

    s = pagina("Importes a comprobar y siguiente paso", 3)
    for i, (label, dato) in enumerate([
        ("Pendiente bruto", datos["pendiente"]), ("Exceso bruto", datos["exceso"]),
        ("Abonos sin vínculo", datos["importe_sin_vinculo"]),
    ]):
        x = .66 + 4.01 * i
        caja(s, x, 1.87, 3.78, 1.48, "", fondo=GRIS)
        caja(s, x+.1, 1.96, 3.57, .41, label, size=15)
        caja(s, x+.1, 2.4, 3.55, .7, euros(dato), size=27, bold=True)
    caja(s, .66, 3.63, 11.9, .6, "Nota de la persona revisora", size=21, bold=True)
    caja(s, .66, 4.17, 11.93, 1.86, nota or "Sin nota registrada.", size=19, fondo=GRIS)
    caja(s, .66, 6.25, 11.9, .6, "Consultar en Excel la referencia de cada registro y los abonos asociados.", size=14, color=VERDE)
    ppt.save(ruta)

def exportar(directorio, aprobaciones, abonos, resultados, sueltos, seleccion, nota):
    directorio = Path(directorio)
    excel = directorio / "papel_de_trabajo.xlsx"
    powerpoint = directorio / "resumen_de_cierre.pptx"
    crear_excel(excel, aprobaciones, abonos, resultados, sueltos, seleccion, nota)
    crear_powerpoint(powerpoint, resultados, sueltos, seleccion, nota)
    return excel, powerpoint
