"""Usa el servidor MCP como lo haría un host (Lab 11, E2): descubre el catálogo y prueba cada primitiva.

Uso (desde la raíz del repositorio):
  python agentes/mcp/cliente/explorar.py                 # lanza el servidor por stdio, como un host real
  python agentes/mcp/cliente/explorar.py --legacy        # cliente antiguo: saludo initialize (2025-11-25)

El host NO conoce las herramientas de antemano: las descubre en tiempo de ejecución con tools/list.
"""
import asyncio
import json
import pathlib
import sys
import tempfile

from mcp import Client, StdioServerParameters

SERVIDOR = pathlib.Path(__file__).resolve().parents[1] / "servidor_mcp" / "sancamilo_mcp.py"


def _texto(r) -> str:
    if getattr(r, "structured_content", None) is not None:
        return json.dumps(r.structured_content, ensure_ascii=False)
    return " ".join(getattr(c, "text", "") for c in r.content)


async def explorar(legacy: bool = False) -> None:
    borradores = tempfile.mkdtemp(prefix="borradores_")          # la prueba de escritura no toca el repositorio
    params = StdioServerParameters(command=sys.executable, args=[str(SERVIDOR), "--borradores", borradores])
    async with Client(params, mode="legacy" if legacy else "auto") as c:
        print(f"Servidor: {c.server_info.name} | protocolo {c.protocol_version}\n")
        print("HERRAMIENTAS (las elige el modelo):")
        for t in (await c.list_tools()).tools:
            escritura = not (t.annotations and t.annotations.read_only_hint)
            print(f"  - {t.name}({', '.join(t.input_schema.get('properties', {}))}) "
                  f"[{'ESCRITURA' if escritura else 'solo lectura'}]")
        print("\nRECURSOS (los elige la aplicación):")
        for r in (await c.list_resources()).resources:
            print(f"  - {r.uri}  {r.title}")
        for r in (await c.list_resource_templates()).resource_templates:
            print(f"  - {r.uri_template}  {r.title} (plantilla)")
        print("\nPROMPTS (los elige el usuario):")
        for p in (await c.list_prompts()).prompts:
            print(f"  - {p.name}({', '.join(a.name for a in p.arguments or [])})")

        print("\nPRUEBAS DE USO:")
        r = await c.call_tool("buscar_producto", {"texto": "papa"})
        print(f"  buscar_producto(papa) → {_texto(r)[:150]} …")
        r = await c.call_tool("liquidacion_por_puesto", {"inicio": "2026-11-16", "fin": "2026-11-22"})
        print(f"  liquidacion_por_puesto → {_texto(r)[:150]} …")
        r = await c.call_tool("pedidos_por_puesto", {"puesto": "12", "estado": "ENVIADO"})
        print(f"  pedidos_por_puesto(ENVIADO) → is_error = {r.is_error} | {_texto(r)[:100]}")
        r = await c.read_resource("sancamilo://adr/006")
        print(f"  read_resource(adr/006) → {r.contents[0].text.splitlines()[0]}")
        try:
            await c.read_resource("sancamilo://adr/../../.env")
        except Exception as e:                                   # error de protocolo, no de negocio
            print(f"  read_resource(adr/../../.env) → rechazado: {type(e).__name__}: {e}")
        r = await c.get_prompt("oferta_del_dia", {"puesto": "12"})
        print(f"  get_prompt(oferta_del_dia) → {r.messages[0].content.text[:70]} …")


if __name__ == "__main__":
    asyncio.run(explorar("--legacy" in sys.argv))
