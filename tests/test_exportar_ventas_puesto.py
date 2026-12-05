"""HU-12 · Exportar el resumen de ventas de un puesto (Lab 12, tarea T1).

Pruebas escritas ANTES del código (specs/hu-12/spec.md). La variable de entorno MODULO elige la versión que
se prueba: `reportes.exportar` (por defecto) o un borrador de `borrador_ia/` (E5). Los pedidos son ficticios
y llegan a su estado recorriendo las transiciones reales del dominio (patrón State del Lab 07).
"""
import csv
import importlib
import io
import os
from datetime import date, datetime
from decimal import Decimal

import pytest

from catalogo import Comerciante, Producto
from pagos import EstadoPago, Pago
from pedidos import Cliente, Pedido

mod = importlib.import_module(os.environ.get("MODULO", "reportes.exportar"))

SEMANA = (date(2026, 11, 16), date(2026, 11, 22))
TASA = Decimal("0.05")
DONA_ROSA = Comerciante("Frutas Doña Rosa", "12", "900000012")
CAMPINA = Comerciante("Lácteos La Campiña", "33", "900000033")


def _pedido(fecha, estado, lineas, rechaza=()):
    """lineas: [(comerciante, producto, precio, cantidad)]; rechaza: puestos que rechazan su subpedido."""
    pedido = Pedido(Cliente("Cliente ficticio", "900000000", "-"))
    pedido.fecha_creacion = datetime.fromisoformat(fecha)
    for comerciante, nombre, precio, cantidad in lineas:
        producto = Producto(nombre, Decimal(precio), "kg", Decimal(cantidad), comerciante)
        pedido.agregar_linea(producto, Decimal(cantidad))
    if estado == "CANCELADO":
        pedido.cancelar("el cliente desistió")
    if estado in ("CREADO", "CANCELADO"):
        return pedido
    pedido.confirmar()
    if estado == "PENDIENTE_PAGO":
        return pedido
    pedido.registrar_pago(Pago(pedido.id, pedido.total(), "DEMO", EstadoPago.CONFIRMADO))
    for pp in pedido.subpedidos:
        if pp.comerciante.numero_puesto in rechaza:
            pp.rechazar("sin stock")
    if estado == "ENTREGADO":
        pedido.marcar_preparado()
        pedido.marcar_entregado()
    return pedido


PEDIDOS = [
    # Cuentan: puesto 12 vende 22.50 en P1 y 28.50 en P2
    _pedido("2026-11-16T09:10", "PAGADO", [(DONA_ROSA, "Palta fuerte", "9.00", "1.5"),
                                           (DONA_ROSA, "Plátano de isla", "4.50", "2"),
                                           (CAMPINA, "Queso paria", "22.00", "1")]),
    _pedido("2026-11-18T11:30", "ENTREGADO", [(DONA_ROSA, "Palta fuerte", "9.00", "2"),
                                              (DONA_ROSA, "Mandarina", "3.50", "3")]),
    # No cuentan: sin cobro, cancelado, subpedido rechazado o fuera del rango
    _pedido("2026-11-17T10:00", "CREADO", [(DONA_ROSA, "Palta fuerte", "9.00", "7")]),
    _pedido("2026-11-19T12:00", "CANCELADO", [(DONA_ROSA, "Palta fuerte", "9.00", "5")]),
    _pedido("2026-11-20T08:45", "PENDIENTE_PAGO", [(DONA_ROSA, "Plátano de isla", "4.50", "10")]),
    _pedido("2026-11-21T16:20", "PAGADO", [(DONA_ROSA, "Palta fuerte", "9.00", "4"),
                                           (CAMPINA, "Queso paria", "22.00", "1")], rechaza=("12",)),
    _pedido("2026-11-15T18:00", "PAGADO", [(DONA_ROSA, "Mandarina", "3.50", "8")]),
    _pedido("2026-11-23T07:30", "PAGADO", [(DONA_ROSA, "Palta fuerte", "9.00", "6")]),
]


def filas(texto):
    return list(csv.reader(io.StringIO(texto.lstrip("﻿")), delimiter=";"))


def exportar(numero_puesto="12", inicio=SEMANA[0], fin=SEMANA[1], pedidos=PEDIDOS):
    return mod.exportar_ventas_puesto_csv(pedidos, numero_puesto, inicio, fin, TASA)


def test_exportacion_de_un_puesto_con_ventas():
    assert filas(exportar()) == [
        ["producto", "unidad", "cantidad", "total_soles"],
        ["Palta fuerte", "kg", "3.50", "31.50"],
        ["Mandarina", "kg", "3.00", "10.50"],
        ["Plátano de isla", "kg", "2.00", "9.00"],
        ["VENDIDO", "", "", "51.00"],
        ["COMISION", "", "", "2.56"],
        ["ABONO", "", "", "48.44"],
    ]


def test_comision_redondeada_por_pedido_issues_01_y_03():
    resumen = {f[0]: Decimal(f[3]) for f in filas(exportar())[-3:]}
    assert resumen["COMISION"] == Decimal("2.56")              # 1.13 + 1.43, no 5 % de 51.00 = 2.55
    assert resumen["ABONO"] == resumen["VENDIDO"] - resumen["COMISION"]


def test_solo_cuentan_las_ventas_cobradas():
    texto = exportar()
    for monto in ("63.00", "45.00", "36.00"):                 # CREADO, CANCELADO/PENDIENTE_PAGO, RECHAZADO
        assert monto not in texto
    assert filas(texto)[1][2] == "3.50"                        # palta: 1.5 + 2, no 7, 5 ni 4 kg más


def test_solo_el_puesto_pedido_y_solo_el_rango():
    texto = exportar()
    assert "Queso paria" not in texto                          # puesto 33, mismo pedido
    assert "Mandarina;kg;3.00;10.50" in texto                  # sin los 8 kg del 15/11
    assert "Palta fuerte;kg;3.50;31.50" in texto               # sin los 6 kg del 23/11


@pytest.mark.parametrize("nombre", ['=HYPERLINK("http://x.invalid","Ver")', "+51 999", "-1+1", "@SUMA(A1)"])
def test_celda_segura_neutraliza_formulas(nombre):
    assert mod._celda_segura(nombre) == "'" + nombre


def test_celda_segura_no_cambia_nombres_normales():
    assert mod._celda_segura("Ají amarillo") == "Ají amarillo"
    assert mod._celda_segura("Papa -amarilla-") == "Papa -amarilla-"


def test_inyeccion_en_el_nombre_de_un_producto_exportado():
    malicioso = '=HYPERLINK("http://x.invalid","Oferta")'
    pedidos = [_pedido("2026-11-17T09:00", "PAGADO", [(DONA_ROSA, malicioso, "5.00", "1")])]
    assert filas(exportar(pedidos=pedidos))[1][0] == "'" + malicioso


def test_rango_de_fechas_invalido():
    with pytest.raises(ValueError, match="inicio"):
        exportar(inicio=date(2026, 11, 22), fin=date(2026, 11, 16))


def test_puesto_sin_ventas():
    assert filas(exportar(numero_puesto="99")) == [
        ["producto", "unidad", "cantidad", "total_soles"],
        ["VENDIDO", "", "", "0.00"],
        ["COMISION", "", "", "0.00"],
        ["ABONO", "", "", "0.00"],
    ]


def test_utf8_con_bom_para_excel():
    assert exportar().startswith("﻿")


# --- E4: pruebas agregadas en la revisión del Pull Request (no se modificó ninguna de las anteriores) ---

@pytest.mark.parametrize("nombre", ["\t=1+1", "\r=1+1"])
def test_celda_segura_neutraliza_tabulador_y_retorno(nombre):
    assert mod._celda_segura(nombre) == "'" + nombre          # OWASP también lista TAB y CR como prefijos


def test_mismo_nombre_con_distinta_unidad_no_se_mezcla():
    pedido = Pedido(Cliente("Cliente ficticio", "900000000", "-"))
    pedido.fecha_creacion = datetime.fromisoformat("2026-11-17T10:00")
    pedido.agregar_linea(Producto("Palta fuerte", Decimal("9.00"), "kg", Decimal("2"), DONA_ROSA), Decimal("2"))
    pedido.agregar_linea(Producto("Palta fuerte", Decimal("2.00"), "unidad", Decimal("5"), DONA_ROSA), Decimal("5"))
    pedido.confirmar()
    pedido.registrar_pago(Pago(pedido.id, pedido.total(), "DEMO", EstadoPago.CONFIRMADO))
    assert filas(exportar(pedidos=[pedido]))[1:3] == [["Palta fuerte", "kg", "2.00", "18.00"],
                                                        ["Palta fuerte", "unidad", "5.00", "10.00"]]


def test_punto_y_coma_en_el_nombre_no_rompe_las_columnas():
    pedidos = [_pedido("2026-11-17T09:00", "PAGADO", [(DONA_ROSA, 'Ají "rocoto"; picante', "6.00", "1")])]
    texto = exportar(pedidos=pedidos)
    assert '"Ají ""rocoto""; picante"' in texto                # el módulo csv lo pone entre comillas
    assert filas(texto)[1] == ['Ají "rocoto"; picante', "kg", "1.00", "6.00"]
