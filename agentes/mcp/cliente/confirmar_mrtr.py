"""Reto B (Lab 11): cliente que muestra una petición de varias vueltas (MRTR) de punta a punta.

El cliente pide `registrar_pedido_borrador`; el servidor responde `input_required` con una pregunta de
confirmación; el usuario responde en la consola y el cliente reintenta `tools/call` con la respuesta y el
`requestState`. Todo pasa por el espía, así que el tráfico queda en trazas/reto-mrtr/<acepta|rechaza>/.

Uso (desde la raíz del repositorio):
  python agentes/mcp/cliente/confirmar_mrtr.py                 # responda s o n en la consola
  python agentes/mcp/cliente/confirmar_mrtr.py --respuesta s   # sin preguntar (para reproducir la evidencia)
  python agentes/mcp/cliente/traza_mcp.py agentes/mcp/trazas/reto-mrtr/acepta   # diagrama de las dos vueltas
"""
import asyncio
import json
import pathlib
import sys
import tempfile

from mcp import Client, StdioServerParameters, types

MCP = pathlib.Path(__file__).resolve().parents[1]
PEDIDO = {"cliente": "Carmen Q.", "celular": "958123456", "entrega": "DELIVERY", "distrito": "Cayma",
          "lineas": [{"producto": "Papa amarilla", "puesto": "41", "cantidad": 2},
                     {"producto": "Palta fuerte", "puesto": "12", "cantidad": 1}]}


def preguntar(mensaje: str, fija: str | None) -> bool:
    print(f"\n[servidor → usuario] {mensaje}")
    for _ in range(5):
        r = fija if fija else input("¿Confirma? [s/n]: ").strip().lower()
        if fija:
            print(f"¿Confirma? [s/n]: {r}")
        if r in ("s", "n"):
            return r == "s"
        print("Respuesta no válida: escriba solo «s» o «n».")
    return False                                                  # ante la duda, no se crea nada


async def main(fija: str | None) -> None:
    borradores = tempfile.mkdtemp(prefix="borradores_")
    vueltas = []

    async def responder(contexto, params):
        vueltas.append(params.message)
        return types.ElicitResult(action="accept", content={"confirmar": preguntar(params.message, fija)})

    ok = None
    async def correr(traza):
        nonlocal ok
        params = StdioServerParameters(command=sys.executable, args=[
            str(MCP / "cliente" / "espia.py"), str(traza), "--",
            sys.executable, str(MCP / "servidor_mcp" / "sancamilo_mcp.py"), "--borradores", borradores])
        async with Client(params, elicitation_callback=responder,
                          client_info=types.Implementation(name="cliente-mrtr", version="1.0")) as c:
            r = await c.call_tool("registrar_pedido_borrador", PEDIDO)
            ok = r.structured_content
    carpeta = MCP / "trazas" / "reto-mrtr" / "pendiente"
    carpeta.mkdir(parents=True, exist_ok=True)
    await correr(carpeta / "mcp_trafico.jsonl")
    destino = MCP / "trazas" / "reto-mrtr" / ("acepta" if ok["estado"] == "CREADO" else "rechaza")
    destino.mkdir(parents=True, exist_ok=True)
    (carpeta / "mcp_trafico.jsonl").replace(destino / "mcp_trafico.jsonl")
    carpeta.rmdir()
    eventos = [json.loads(l) for l in (destino / "mcp_trafico.jsonl").read_text(encoding="utf-8").splitlines()]
    llamadas = [e for e in eventos if e["msg"].get("method") == "tools/call"]
    print(f"\nResultado: {json.dumps(ok, ensure_ascii=False)}")
    print(f"Vueltas: {len(llamadas)} tools/call ({len(vueltas)} pregunta al usuario). "
          f"Archivos creados: {sorted(p.name for p in pathlib.Path(borradores).iterdir()) or 'ninguno'}")
    print(f"Tráfico: {destino.relative_to(MCP.parents[1]).as_posix()}/mcp_trafico.jsonl")


if __name__ == "__main__":
    fija = sys.argv[sys.argv.index("--respuesta") + 1] if "--respuesta" in sys.argv else None
    asyncio.run(main(fija))
