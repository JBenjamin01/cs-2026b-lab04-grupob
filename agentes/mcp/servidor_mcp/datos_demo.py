"""Carga los datos FICTICIOS del servidor MCP como objetos del dominio (Lab 11).

No se duplica lógica de negocio: los productos son `catalogo.Producto`, los pedidos son `pedidos.Pedido` y
cada pedido llega a su estado recorriendo las transiciones reales del patrón State del Lab 07
(confirmar, registrar_pago, marcar_listo, rechazar, ...). Si una transición no existe en el dominio, la
carga falla: los datos no pueden contradecir la máquina de estados.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from catalogo import Comerciante, Producto
from mercados import RepositorioMercadosEnMemoria, cargar_datos_iniciales
from pagos import Pago
from pagos.modelos import EstadoPago
from pedidos import Cliente, Pedido

ARCHIVO = Path(__file__).resolve().parents[1] / "datos" / "sancamilo_demo.json"


@dataclass
class Datos:
    puestos: dict[str, dict]                      # numero -> ficha del puesto (incluye el Comerciante)
    productos: list[Producto]                     # catálogo actual (stock de hoy)
    pedidos: list[Pedido]
    mercados: RepositorioMercadosEnMemoria
    mercado_de_puesto: dict[str, str] = field(default_factory=dict)


def _llevar_subpedido(pp, estado: str, motivo: str | None) -> None:
    """Un subpedido recién pagado está RECIBIDO; desde ahí se aplica la transición del dominio."""
    if estado == "LISTO" or estado in ("RECOGIDO", "ENTREGADO"):
        pp.marcar_listo()
    if estado in ("RECOGIDO", "ENTREGADO"):
        pp.marcar_recogido(uuid4(), "DEMO")
    if estado == "RECHAZADO":
        pp.rechazar(motivo or "sin motivo")


def _reproducir(pedido: Pedido, d: dict) -> None:
    """Recorre las transiciones reales hasta el estado guardado en los datos."""
    destino = d["estado"]
    if destino == "CANCELADO":
        pedido.cancelar("cancelado por el cliente")
        return
    if destino == "CREADO":
        return
    pedido.confirmar()
    if destino == "PENDIENTE_PAGO":
        return
    pedido.registrar_pago(Pago(pedido.id, pedido.total(), "DEMO", EstadoPago.CONFIRMADO))
    for pp, sp in zip(pedido.subpedidos, d["subpedidos"]):
        _llevar_subpedido(pp, sp["estado"], sp.get("motivo"))
    if destino in ("PREPARADO", "EN_CAMINO", "ENTREGADO"):
        pedido.marcar_preparado()
    if destino == "EN_CAMINO":
        pedido.marcar_en_camino()
    if destino == "ENTREGADO":
        pedido.marcar_entregado()
    assert pedido.estado == destino, f"{d['codigo']}: quedó {pedido.estado}, se esperaba {destino}"


def cargar(archivo: Path = ARCHIVO) -> Datos:
    crudo = json.loads(Path(archivo).read_text(encoding="utf-8"))
    puestos = {}
    for p in crudo["puestos"]:
        puestos[p["numero"]] = dict(p, comerciante=Comerciante(p["nombre"], p["numero"], p["celular"]))
    productos = [Producto(x["nombre"], Decimal(x["precio"]), x["unidad"], Decimal(x["stock"]),
                          puestos[x["puesto"]]["comerciante"], x["disponible"]) for x in crudo["productos"]]
    precios = {(x["puesto"], x["nombre"]): (Decimal(x["precio"]), x["unidad"]) for x in crudo["productos"]}
    pedidos = []
    for d in crudo["pedidos"]:
        pedido = Pedido(Cliente(d["cliente"], "900000000", "-"), d["entrega"], d["distrito"], d["codigo"], d["mercado"])
        pedido.fecha_creacion = datetime.fromisoformat(d["fecha"])
        for sp in d["subpedidos"]:
            for nombre, cantidad in sp["lineas"]:
                precio, unidad = precios[(sp["puesto"], nombre)]
                # Producto «histórico» del pedido: su stock no se descuenta del catálogo de hoy
                historico = Producto(nombre, precio, unidad, Decimal(cantidad), puestos[sp["puesto"]]["comerciante"])
                pedido.agregar_linea(historico, Decimal(cantidad))
        _reproducir(pedido, d)
        pedidos.append(pedido)
    return Datos(puestos, productos, pedidos, RepositorioMercadosEnMemoria(cargar_datos_iniciales()),
                 {n: p["mercado"] for n, p in puestos.items()})
