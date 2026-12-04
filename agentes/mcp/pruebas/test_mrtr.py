"""Reto B (Lab 11): peticiones de varias vueltas (MRTR, especificación 2026-07-28).

`registrar_pedido_borrador` ya no escribe en la primera llamada: devuelve un resultado `input_required` con una
pregunta de confirmación (elicitation) y un `requestState` sellado. El archivo solo se crea cuando el cliente
reintenta `tools/call` con la respuesta del usuario y ese mismo estado. Sin LLM ni red.
"""
import asyncio
import json
import pathlib
import sys
from decimal import Decimal

import pytest
from mcp import Client, MCPError, StdioServerParameters, types

import sancamilo_mcp as srv
from agente.herramientas_mcp import HerramientasMCP

ARGS = {"cliente": "Carmen Q.", "celular": "958123456", "entrega": "DELIVERY", "distrito": "Cayma",
        "lineas": [{"producto": "Papa amarilla", "puesto": "41", "cantidad": 2},
                   {"producto": "Palta fuerte", "puesto": "12", "cantidad": 1}]}
SI = types.ElicitResult(action="accept", content={"confirmar": True})
MCP = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def borradores(tmp_path, monkeypatch):
    monkeypatch.setattr(srv, "BORRADORES", tmp_path)
    return tmp_path


def con_cliente(coro_fn, respuesta=SI, preguntas=None):
    """Cliente con capacidad elicitation; `preguntas` acumula los mensajes que recibió el usuario."""
    async def responder(contexto, params):
        if preguntas is not None:
            preguntas.append(params.message)
        return respuesta

    async def _run():
        async with Client(srv.mcp, elicitation_callback=responder) as c:
            return await coro_fn(c)
    return asyncio.run(_run())


def primera_vuelta(c, args=ARGS):
    return c.session.call_tool("registrar_pedido_borrador", args, allow_input_required=True)


def test_la_primera_vuelta_es_input_required_y_no_escribe(borradores):
    r = con_cliente(primera_vuelta)
    assert isinstance(r, types.InputRequiredResult) and r.result_type == "input_required"
    (pedido,) = r.input_requests.values()
    assert pedido.method == "elicitation/create"
    assert "Carmen Q." in pedido.params.message and "Total S/ 24.60" in pedido.params.message
    assert pedido.params.requested_schema["required"] == ["confirmar"]
    assert r.request_state                                           # estado opaco que el cliente devuelve
    assert list(borradores.iterdir()) == []                          # todavía no se escribió nada


def test_la_segunda_vuelta_con_la_confirmacion_crea_el_borrador(borradores):
    async def dos_vueltas(c):
        r1 = await primera_vuelta(c)
        (clave,) = r1.input_requests
        return await c.session.call_tool("registrar_pedido_borrador", ARGS, input_responses={clave: SI},
                                         request_state=r1.request_state, allow_input_required=True)
    r2 = con_cliente(dos_vueltas)
    assert isinstance(r2, types.CallToolResult) and not r2.is_error
    assert r2.structured_content["borrador"] == "BORRADOR-01"
    guardado = json.loads((borradores / "BORRADOR-01.json").read_text(encoding="utf-8"))
    assert guardado["confirmado_por"] == "usuario (MRTR)" and guardado["total"] == 24.6


def test_el_cliente_del_sdk_maneja_las_dos_vueltas_solo(borradores):
    preguntas = []
    r = con_cliente(lambda c: c.call_tool("registrar_pedido_borrador", ARGS), preguntas=preguntas)
    assert not r.is_error and r.structured_content["estado"] == "CREADO"
    assert len(preguntas) == 1                                       # se preguntó una sola vez
    assert [f.name for f in borradores.iterdir()] == ["BORRADOR-01.json"]


@pytest.mark.parametrize("respuesta", [
    types.ElicitResult(action="accept", content={"confirmar": False}),
    types.ElicitResult(action="decline"),
    types.ElicitResult(action="cancel"),
])
def test_si_el_usuario_no_confirma_no_se_crea_nada(borradores, respuesta):
    r = con_cliente(lambda c: c.call_tool("registrar_pedido_borrador", ARGS), respuesta=respuesta)
    assert not r.is_error                                            # no es un error: el usuario decidió
    assert r.structured_content["estado"] == "DESCARTADO" and r.structured_content["borrador"] == ""
    assert list(borradores.iterdir()) == []


def test_un_cliente_sin_elicitation_no_puede_escribir(borradores):
    async def sin_capacidad():
        async with Client(srv.mcp) as c:
            return await c.call_tool("registrar_pedido_borrador", ARGS)
    r = asyncio.run(sin_capacidad())
    assert r.is_error and "elicitation" in r.content[0].text
    assert list(borradores.iterdir()) == []


def test_los_datos_invalidos_se_rechazan_antes_de_preguntar(borradores):
    preguntas = []
    r = con_cliente(lambda c: c.call_tool("registrar_pedido_borrador", dict(ARGS, celular="958 123 456")),
                    preguntas=preguntas)
    assert r.is_error and "sin espacios" in r.content[0].text
    assert preguntas == []                                           # no se molesta al usuario con datos malos


def test_un_request_state_alterado_se_rechaza(borradores):
    async def alterado(c):
        r1 = await primera_vuelta(c)
        (clave,) = r1.input_requests
        try:
            await c.session.call_tool("registrar_pedido_borrador", ARGS, input_responses={clave: SI},
                                      request_state=r1.request_state[:-6] + "AAAAAA", allow_input_required=True)
        except MCPError as e:                                        # error de protocolo (JSON-RPC)
            return str(e)
    assert "Invalid or expired requestState" in con_cliente(alterado)
    assert list(borradores.iterdir()) == []


def test_la_confirmacion_no_sirve_para_otro_pedido(borradores):
    async def reutilizada(c):
        r1 = await primera_vuelta(c)
        (clave,) = r1.input_requests
        otro = dict(ARGS, cliente="Otra persona")
        try:
            await c.session.call_tool("registrar_pedido_borrador", otro, input_responses={clave: SI},
                                      request_state=r1.request_state, allow_input_required=True)
        except MCPError as e:                                        # el estado está atado a los argumentos
            return str(e)
    assert "requestState" in con_cliente(reutilizada)
    assert list(borradores.iterdir()) == []


def test_si_el_total_cambia_entre_vueltas_se_vuelve_a_preguntar(borradores, monkeypatch):
    palta = next(p for p in srv.DATOS.productos if p.nombre == "Palta fuerte")

    async def cambia_el_precio(c):
        r1 = await primera_vuelta(c)
        (clave,) = r1.input_requests
        monkeypatch.setattr(palta, "precio", Decimal("10.00"))      # sube la palta entre las dos vueltas
        return await c.session.call_tool("registrar_pedido_borrador", ARGS, input_responses={clave: SI},
                                         request_state=r1.request_state, allow_input_required=True)
    r2 = con_cliente(cambia_el_precio)
    assert isinstance(r2, types.InputRequiredResult)                 # el «sí» era para S/ 24.60, no para S/ 25.60
    (pregunta,) = r2.input_requests.values()
    assert "Total S/ 25.60" in pregunta.params.message
    assert list(borradores.iterdir()) == []


def test_el_parametro_de_confirmacion_no_aparece_en_el_catalogo():
    async def catalogo():
        async with Client(srv.mcp) as c:
            return [t for t in (await c.list_tools()).tools if t.name == "registrar_pedido_borrador"][0]
    t = asyncio.run(catalogo())
    assert "confirmacion" not in t.input_schema["properties"]        # lo llena el servidor, no el modelo


def test_el_agente_del_lab10_responde_la_confirmacion_por_stdio(tmp_path):
    preguntas = []
    params = StdioServerParameters(command=sys.executable, args=[
        str(MCP / "servidor_mcp" / "sancamilo_mcp.py"), "--borradores", str(tmp_path)])
    h = HerramientasMCP(params, confirmar=lambda mensaje: preguntas.append(mensaje) or True)
    try:
        obs = h.registrar_pedido_borrador(**ARGS)
    finally:
        h.cerrar()
    assert json.loads(obs)["borrador"] == "BORRADOR-01" and len(preguntas) == 1
    assert (tmp_path / "BORRADOR-01.json").exists()
