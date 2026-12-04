"""Pruebas de contrato del servidor MCP (Lab 11, E3). Sin LLM y sin red.

El cliente oficial se conecta al servidor en el mismo proceso (Client(srv.mcp)): las pruebas fijan el
contrato que ve cualquier host: catálogo estable y documentado, una sola herramienta de escritura, salida
estructurada, errores que explican cómo corregir y recursos que rechazan rutas peligrosas.
"""
import asyncio
import json

import pytest
from mcp import Client, types

import sancamilo_mcp as srv

HERRAMIENTAS = ["buscar_producto", "pedidos_por_puesto", "liquidacion_por_puesto", "registrar_pedido_borrador"]
PRESUPUESTO_TOKENS = 800                    # E6: costo de contexto máximo del catálogo por llamada al modelo
LINEAS_OK = [{"producto": "Papa amarilla", "puesto": "41", "cantidad": 2},
             {"producto": "Palta fuerte", "puesto": "12", "cantidad": 1}]


def correr(coro_fn, confirmar=None):
    """confirmar: True/False responde la confirmación MRTR del borrador (reto B); None = cliente sin elicitation."""
    async def responder(contexto, params):
        return types.ElicitResult(action="accept", content={"confirmar": confirmar})

    async def _run():
        async with Client(srv.mcp, elicitation_callback=responder if confirmar is not None else None) as c:
            return await coro_fn(c)
    return asyncio.run(_run())


def llamar(nombre, args, confirmar=None):
    return correr(lambda c: c.call_tool(nombre, args), confirmar)


def texto(r) -> str:
    return " ".join(getattr(c, "text", "") for c in r.content)


# ---------------------------------- catálogo ----------------------------------
def test_catalogo_estable_y_documentado():
    tools = correr(lambda c: c.list_tools()).tools
    assert [t.name for t in tools] == HERRAMIENTAS                    # orden determinista (facilita la caché)
    for t in tools:
        assert t.description and len(t.description) > 30, f"{t.name} sin descripción útil"
        assert t.input_schema["type"] == "object"
        assert t.title, f"{t.name} sin título para el usuario"


def test_el_catalogo_cabe_en_el_presupuesto_de_contexto():
    """E6: lo que el host envía al modelo en CADA llamada (nombre, descripción e inputSchema), ~4 car./token."""
    tools = correr(lambda c: c.list_tools()).tools
    tokens = sum(len(json.dumps({"name": t.name, "description": t.description, "input_schema": t.input_schema},
                                ensure_ascii=False)) // 4 for t in tools)
    assert tokens <= PRESUPUESTO_TOKENS, f"catálogo de ~{tokens} tokens"


def test_los_valores_validos_viajan_en_el_esquema():
    tools = {t.name: t for t in correr(lambda c: c.list_tools()).tools}
    assert tools["buscar_producto"].input_schema["properties"]["mercado"]["enum"] == ["SAN_CAMILO", "ALTIPLANO", "RIO_SECO"]
    assert "RECIBIDO" in tools["pedidos_por_puesto"].input_schema["properties"]["estado"]["enum"]
    linea = tools["registrar_pedido_borrador"].input_schema["$defs"]["LineaBorrador"]
    assert linea["required"] == ["producto", "puesto", "cantidad"]


def test_minimo_privilegio_una_sola_herramienta_de_escritura():
    tools = correr(lambda c: c.list_tools()).tools
    escritura = [t.name for t in tools if not (t.annotations and t.annotations.read_only_hint)]
    assert escritura == ["registrar_pedido_borrador"]


def test_la_escritura_esta_anotada_como_no_destructiva_ni_idempotente():
    t = next(t for t in correr(lambda c: c.list_tools()).tools if t.name == "registrar_pedido_borrador")
    assert t.annotations.read_only_hint is False
    assert t.annotations.destructive_hint is False
    assert t.annotations.idempotent_hint is False                     # dos llamadas = dos borradores


# ---------------------------------- herramientas ----------------------------------
def test_liquidacion_tiene_salida_estructurada_y_cuadra_al_centimo():
    t = next(t for t in correr(lambda c: c.list_tools()).tools if t.name == "liquidacion_por_puesto")
    assert set(t.output_schema["properties"]) >= {"puestos", "comision_total", "pedidos_contados"}
    r = llamar("liquidacion_por_puesto", {"inicio": "2026-11-16", "fin": "2026-11-22"})
    assert not r.is_error
    liq = r.structured_content
    assert liq["pedidos_contados"] == 4                               # sin el cancelado ni el pendiente de pago
    assert liq["puestos"]["Frutas Doña Rosa"] == {"vendido": 49.5, "comision": 2.49, "abono": 47.01}
    for fila in liq["puestos"].values():                              # issue 03: abono + comisión = vendido
        assert round(fila["abono"] + fila["comision"], 2) == fila["vendido"]


def test_buscar_producto_no_muestra_agotados_ni_no_publicados():
    r = llamar("buscar_producto", {"texto": "papa amarilla"})
    puestos = [p["puesto"] for p in r.structured_content["result"]]
    assert puestos == ["41"]                                          # el puesto 27 la tiene con stock 0
    assert llamar("buscar_producto", {"texto": "limón"}).structured_content["result"] == []
    del_puesto = llamar("buscar_producto", {"puesto": "12"}).structured_content["result"]
    assert [p["producto"] for p in del_puesto] == ["Palta fuerte", "Plátano de isla"]   # sin el limón no publicado


@pytest.mark.parametrize("nombre, args, pista", [
    ("buscar_producto", {"texto": "papa", "mercado": "San Camilo"}, "'SAN_CAMILO', 'ALTIPLANO' or 'RIO_SECO'"),
    ("buscar_producto", {"mercado": "SAN_CAMILO"}, "Indique texto"),
    ("liquidacion_por_puesto", {"inicio": "16/11/2026", "fin": "22/11/2026"}, "AAAA-MM-DD"),
    ("liquidacion_por_puesto", {"inicio": "2026-11-22", "fin": "2026-11-16"}, "anterior o igual"),
    ("pedidos_por_puesto", {"puesto": "doce"}, "de 1 a 3 dígitos"),
    ("pedidos_por_puesto", {"puesto": "12", "estado": "ENVIADO"}, "'RECIBIDO'"),
    ("pedidos_por_puesto", {"puesto": "99"}, "Puestos registrados"),
])
def test_los_errores_de_entrada_explican_como_corregir(nombre, args, pista):
    r = llamar(nombre, args)
    assert r.is_error                                                 # error de negocio (isError), no de protocolo
    assert pista in texto(r)


def test_registrar_pedido_borrador_solo_crea_archivos_nuevos(tmp_path, monkeypatch):
    monkeypatch.setattr(srv, "BORRADORES", tmp_path)
    (tmp_path / "BORRADOR-01.json").write_text("existente", encoding="utf-8")
    r = llamar("registrar_pedido_borrador", {"cliente": "Carmen Q.", "celular": "958123456", "lineas": LINEAS_OK,
                                             "entrega": "DELIVERY", "distrito": "Cayma"}, confirmar=True)
    assert not r.is_error
    assert r.structured_content["borrador"] == "BORRADOR-02"
    assert r.structured_content["estado"] == "CREADO"                 # no reserva stock ni cobra
    assert r.structured_content["total"] == 24.6                      # 16.60 + S/ 8 de envío a Cayma
    assert (tmp_path / "BORRADOR-01.json").read_text(encoding="utf-8") == "existente"
    assert sorted(f.name for f in tmp_path.iterdir()) == ["BORRADOR-01.json", "BORRADOR-02.json"]


@pytest.mark.parametrize("cambio, pista", [
    ({"celular": "958 123 456"}, "sin espacios"),
    ({"lineas": [{"producto": "Papa amarilla", "puesto": "27", "cantidad": 2}]}, "buscar_producto"),   # agotada
    ({"lineas": [{"producto": "Palta fuerte", "puesto": "12", "cantidad": 99}]}, "como máximo"),
    ({"entrega": "DELIVERY", "distrito": ""}, "distrito"),
])
def test_registrar_rechaza_entradas_invalidas_sin_crear_nada(tmp_path, monkeypatch, cambio, pista):
    monkeypatch.setattr(srv, "BORRADORES", tmp_path)
    args = dict({"cliente": "Carmen Q.", "celular": "958123456", "lineas": LINEAS_OK}, **cambio)
    r = llamar("registrar_pedido_borrador", args, confirmar=True)
    assert r.is_error and pista in texto(r)
    assert list(tmp_path.iterdir()) == []


# ---------------------------------- recursos y prompts ----------------------------------
def test_recursos_y_plantillas_publicados():
    fijos = [str(r.uri) for r in correr(lambda c: c.list_resources()).resources]
    plantillas = [r.uri_template for r in correr(lambda c: c.list_resource_templates()).resource_templates]
    assert fijos == ["sancamilo://puestos", "sancamilo://pedidos/estados"]
    assert plantillas == ["sancamilo://mercados/{codigo}", "sancamilo://adr/{numero}"]
    puestos = correr(lambda c: c.read_resource("sancamilo://puestos")).contents[0].text
    assert "celular" not in puestos                                   # sin datos de contacto


@pytest.mark.parametrize("uri", ["sancamilo://adr/../../secretos", "sancamilo://adr/abc", "sancamilo://adr/0011",
                                 "sancamilo://adr/..%2F..%2F.env", "sancamilo://mercados/san_camilo"])
def test_recursos_plantilla_rechazan_rutas_y_valores_invalidos(uri):
    with pytest.raises(Exception):
        correr(lambda c: c.read_resource(uri))


def test_recurso_plantilla_acepta_un_adr_existente():
    r = correr(lambda c: c.read_resource("sancamilo://adr/001"))
    assert r.contents[0].text.startswith("# ADR-001")


def test_prompt_criterios_reutiliza_la_version_3_1_del_lab09():
    r = correr(lambda c: c.get_prompt("criterios_aceptacion", {"historia": "Como cliente quiero pagar con Yape"}))
    cuerpo = r.messages[0].content.text
    assert "analista de calidad (QA)" in cuerpo and "Como cliente quiero pagar con Yape" in cuerpo
    assert "{{" not in cuerpo                                         # no quedan variables sin reemplazar
