"""Lectura y conciliación de devoluciones sobre el caso sintético del curso."""

import re
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import load_workbook

RECURSOS = Path(__file__).resolve().parent / "recursos"
APROBACIONES = ("id_devolucion", "fecha_aprobacion", "importe_eur")
ABONOS = ("id_abono", "referencia", "fecha_abono", "importe_eur")
ESTADOS = {
    "cuadra": "Cuadra en los datos",
    "parcial": "Abono parcial",
    "exceso": "Abono en exceso",
    "sin_abono": "Sin abono vinculado",
    "sin_referencia": "Sin referencia",
    "referencia_desconocida": "Referencia desconocida",
}

def leer_xlsx(ruta, hoja, cabecera):
    if Path(ruta).suffix.lower() != ".xlsx":
        raise ValueError(f"{hoja}: selecciona un archivo .xlsx.")
    libro = load_workbook(ruta, read_only=True, data_only=False)
    try:
        if hoja not in libro:
            raise ValueError(f"Falta la hoja {hoja}. Descarga el ejemplo para ver el formato.")
        filas = libro[hoja].iter_rows(max_col=len(cabecera), values_only=True)
        if tuple(next(filas, ())) != cabecera:
            raise ValueError(f"{hoja}: se esperan las columnas {', '.join(cabecera)}.")
        datos = []
        ids = set()
        for numero, fila in enumerate(filas, 2):
            if numero > 2001:
                raise ValueError(f"{hoja}: usa un máximo de 2.000 filas.")
            if all(x is None for x in fila):
                continue
            try:
                clave = identificador(fila[0])
                if clave in ids:
                    raise ValueError(f"El identificador {clave} está repetido.")
                ids.add(clave)
                ref = ""
                if hoja == "Abonos" and fila[1] is not None and str(fila[1]).strip():
                    ref = identificador(fila[1])
                datos.append({
                    "id": clave, "referencia": ref, "fila": numero,
                    "fecha": fecha_iso(fila[-2]), "cent": centimos(fila[-1]),
                })
            except ValueError as error:
                raise ValueError(f"{hoja}, fila {numero}. {error}") from error
        return datos
    finally:
        libro.close()

def identificador(valor):
    if not isinstance(valor, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,32}", valor.strip()):
        raise ValueError("Usa identificadores de hasta 32 caracteres con letras, números o guiones.")
    return valor.strip().upper()

def fecha_iso(valor):
    try:
        if isinstance(valor, datetime):
            return valor.date().isoformat()
        return date.fromisoformat(str(valor)).isoformat()
    except ValueError as error:
        raise ValueError("Usa una fecha de Excel o una fecha ISO (AAAA-MM-DD).") from error

def centimos(valor):
    try:
        cantidad = Decimal(str(valor))
    except InvalidOperation as error:
        raise ValueError("El importe ha de ser un número en euros.") from error
    if not cantidad.is_finite() or not 0 < cantidad <= 1_000_000 or cantidad * 100 % 1:
        raise ValueError("Usa importes positivos de hasta 1.000.000 € y como máximo dos decimales.")
    return int(cantidad * 100)

def conciliar(aprobaciones, abonos):
    vigentes = {a["id"] for a in aprobaciones}
    if not vigentes:
        raise ValueError("El fichero de aprobaciones está vacío.")
    vinculados = defaultdict(list)
    sin_vinculo = []
    for abono in abonos:
        ref = abono["referencia"]
        if ref in vigentes:
            vinculados[ref].append(abono)
        else:
            estado = "referencia_desconocida" if ref else "sin_referencia"
            sin_vinculo.append({**abono, "estado": estado, "clave": abono["id"]})
    resultados = []
    for aprobado in aprobaciones:
        grupo = vinculados[aprobado["id"]]
        abonado = sum(a["cent"] for a in grupo)
        diferencia = aprobado["cent"] - abonado
        estado = "sin_abono" if not grupo else "parcial" if diferencia > 0 else "exceso" if diferencia < 0 else "cuadra"
        repetidos = Counter((a["fecha"], a["cent"]) for a in grupo)
        resultados.append({
            **aprobado, "clave": aprobado["id"], "estado": estado,
            "abonado": abonado, "diferencia": diferencia, "abonos": grupo,
            "posible_duplicado": any(n > 1 for n in repetidos.values()),
        })
    return resultados, sin_vinculo

def resumen(resultados, sin_vinculo, seleccion):
    return {
        "aprobaciones": len(resultados),
        "cuadran": sum(r["estado"] == "cuadra" and not r["posible_duplicado"] for r in resultados),
        "diferencias": sum(r["estado"] != "cuadra" or r["posible_duplicado"] for r in resultados),
        "sin_vinculo": len(sin_vinculo),
        "aprobado": sum(r["cent"] for r in resultados),
        "abonado": sum(r["abonado"] for r in resultados),
        "pendiente": sum(max(0, r["diferencia"]) for r in resultados),
        "exceso": sum(max(0, -r["diferencia"]) for r in resultados),
        "importe_sin_vinculo": sum(r["cent"] for r in sin_vinculo),
        "seleccionados": len(seleccion),
    }

def euros(valor):
    return f"{valor / 100:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".") + " €"

def referencias(registro):
    if "abonos" in registro:
        origen = [f"Aprobaciones!A{registro['fila']}"]
        return ", ".join(origen + [f"Abonos!A{a['fila']}" for a in registro["abonos"]])
    return f"Abonos!A{registro['fila']}"

def observacion(registro):
    estado = ESTADOS[registro["estado"]]
    if registro.get("posible_duplicado"):
        return f"{estado} · posible duplicado"
    return estado
