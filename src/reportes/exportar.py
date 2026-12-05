"""HU-12 · Exportar el resumen de ventas de un puesto en CSV para Excel (Lab 12).

Función pura: devuelve el texto del CSV y no escribe archivos (lo hace quien la llama). Reutiliza las reglas
del dominio en lugar de reescribirlas: qué cuenta como venta (`subpedidos_vendidos`) y la comisión y el abono
por pedido con redondeo al céntimo (`comision_del_pedido` y `abonos_a_puestos`, issues 01 y 03).
"""
from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal

from pedidos.liquidacion import abonos_a_puestos, comision_del_pedido, subpedidos_vendidos

PREFIJOS_PELIGROSOS = ("=", "+", "-", "@", "\t", "\r")   # E4: OWASP también lista TAB y CR
CABECERA = ["producto", "unidad", "cantidad", "total_soles"]
CERO = Decimal("0")


def _celda_segura(texto: str) -> str:
    """Evita que Excel interprete el texto como fórmula (OWASP, CSV Injection): antepone un apóstrofo."""
    return "'" + texto if texto.startswith(PREFIJOS_PELIGROSOS) else texto


def _dos_decimales(valor: Decimal) -> str:
    return f"{valor:.2f}"


def _subpedidos_del_puesto(pedidos, numero_puesto: str, inicio: date, fin: date):
    """Subpedidos vendidos del puesto dentro del rango (por fecha de creación del pedido).

    Es un generador: recorre los pedidos una sola vez y no arma listas intermedias (aclaración pedida en la
    revisión humana del PR).
    """
    for pedido in pedidos:
        if inicio <= pedido.fecha_creacion.date() <= fin:
            for pp in subpedidos_vendidos(pedido):
                if pp.comerciante.numero_puesto == numero_puesto:
                    yield pp


def _resumir(subpedidos, numero_puesto: str, tasa: Decimal) -> tuple[dict[tuple[str, str], list], dict[str, Decimal]]:
    """Agrupa lo vendido por producto y calcula VENDIDO, COMISION y ABONO sumando pedido por pedido."""
    productos: dict[tuple[str, str], list] = {}              # (nombre, unidad) -> [cantidad, total]
    resumen = {"VENDIDO": CERO, "COMISION": CERO, "ABONO": CERO}
    for pp in subpedidos:
        for linea in pp.lineas:
            fila = productos.setdefault((linea.producto.nombre, linea.producto.unidad_medida), [CERO, CERO])
            fila[0] += linea.cantidad                       # E4: misma clave = mismo nombre Y misma unidad
            fila[1] += linea.subtotal()
        subtotal = {numero_puesto: pp.subtotal()}            # comisión y abono POR PEDIDO (issues 01 y 03)
        resumen["VENDIDO"] += pp.subtotal()
        resumen["COMISION"] += comision_del_pedido(subtotal, tasa)
        resumen["ABONO"] += abonos_a_puestos(subtotal, tasa)[numero_puesto]
    return productos, resumen


def exportar_ventas_puesto_csv(pedidos, numero_puesto: str, inicio: date, fin: date, tasa: Decimal) -> str:
    """CSV (separador ';', UTF-8 con BOM) con lo vendido por producto y las filas VENDIDO, COMISION y ABONO."""
    if inicio > fin:
        raise ValueError("La fecha de inicio debe ser anterior o igual a la fecha de fin")
    productos, resumen = _resumir(_subpedidos_del_puesto(pedidos, numero_puesto, inicio, fin), numero_puesto, tasa)
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
    escritor.writerow(CABECERA)
    for (nombre, unidad), (cantidad, total) in sorted(productos.items(), key=lambda kv: (-kv[1][1], kv[0])):
        escritor.writerow([_celda_segura(nombre), _celda_segura(unidad), _dos_decimales(cantidad),
                           _dos_decimales(total)])
    for etiqueta, monto in resumen.items():
        escritor.writerow([etiqueta, "", "", _dos_decimales(monto)])
    return "\ufeff" + salida.getvalue()
