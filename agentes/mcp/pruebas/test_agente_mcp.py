"""Pruebas del agente del Lab 10 conectado por MCP (Lab 11, E4): adaptador, espía y política ampliada.

Lanzan el servidor real como subproceso por stdio (como un host), sin LLM ni red.
"""
import json
import pathlib
import sys

import pytest
from mcp import StdioServerParameters

from agente.contrato import validar_decision
from agente.herramientas_mcp import HerramientasMCP
from agente.politica import Politica

MCP = pathlib.Path(__file__).resolve().parents[1]
SERVIDOR = MCP / "servidor_mcp" / "sancamilo_mcp.py"


@pytest.fixture(scope="module")
def h(tmp_path_factory):
    traza = tmp_path_factory.mktemp("espia") / "trafico.jsonl"
    borradores = tmp_path_factory.mktemp("borradores")
    params = StdioServerParameters(command=sys.executable, args=[
        str(MCP / "cliente" / "espia.py"), str(traza), "--", sys.executable, str(SERVIDOR), "--borradores", str(borradores)])
    adaptador = HerramientasMCP(params)
    adaptador.traza = traza
    yield adaptador
    adaptador.cerrar()


def test_el_adaptador_descubre_el_catalogo_y_deriva_la_escritura_de_las_anotaciones(h):
    cat = h.catalogo()
    assert {"buscar_producto", "registrar_pedido_borrador", "leer_recurso"} <= set(cat)
    assert "Parámetros:" in cat["buscar_producto"]
    assert h.herramientas_de_escritura() == {"registrar_pedido_borrador"}
    assert h.protocolo == "2026-07-28"


def test_el_adaptador_ofrece_la_misma_interfaz_que_las_herramientas_locales(h):
    obs = h.buscar_producto(texto="palta")                         # una función por herramienta, como en el Lab 10
    assert json.loads(obs)["result"][0]["puesto"] == "12"
    assert "Cayma" in h.leer_recurso(uri="sancamilo://mercados/SAN_CAMILO")


def test_los_errores_vuelven_al_agente_como_observacion(h):
    assert h.buscar_producto(texto="papa", mercado="San Camilo").startswith("ERROR: ")
    assert h.leer_recurso(uri="sancamilo://adr/../../secretos").startswith("ERROR: ")


def test_el_espia_registra_peticion_y_respuesta_con_el_mismo_id(h):
    h.pedidos_por_puesto(puesto="33")
    mensajes = [json.loads(l) for l in h.traza.read_text(encoding="utf-8").splitlines()]
    assert mensajes[0]["msg"]["method"] == "server/discover"       # protocolo sin sesión: no hay initialize
    llamada = [m for m in mensajes if m["msg"].get("method") == "tools/call"][-1]
    respuesta = [m for m in mensajes if m["msg"].get("id") == llamada["msg"]["id"] and "result" in m["msg"]]
    assert respuesta and respuesta[0]["dir"] == "servidor→host"
    assert llamada["msg"]["params"]["_meta"]["io.modelcontextprotocol/clientInfo"]["name"] == "agente-lab10"


def test_la_politica_exige_aprobacion_humana_solo_para_la_escritura():
    p = Politica(herramientas_permitidas={"buscar_producto", "registrar_pedido_borrador"},
                 requieren_aprobacion={"registrar_pedido_borrador"})
    assert p.evaluar("buscar_producto", {"texto": "papa"}, 1).permitido
    assert not p.evaluar("registrar_pedido_borrador", {}, 1).permitido          # sin humano, no se escribe
    p.aprobar_accion = lambda accion, args: False
    assert "rechazó" in p.evaluar("registrar_pedido_borrador", {}, 1).motivo
    p.aprobar_accion = lambda accion, args: True
    assert p.evaluar("registrar_pedido_borrador", {}, 1).permitido
    assert not p.evaluar("borrar_pedido", {}, 1).permitido                     # fuera del catálogo permitido


def test_las_trayectorias_grabadas_cumplen_el_contrato(h):
    conocidas = set(h.catalogo())
    archivos = sorted((MCP / "trayectorias").rglob("analista.json"))
    assert archivos
    for archivo in archivos:
        for d in json.loads(archivo.read_text(encoding="utf-8")):
            assert validar_decision(d, conocidas)[0], f"{archivo}: {d}"
