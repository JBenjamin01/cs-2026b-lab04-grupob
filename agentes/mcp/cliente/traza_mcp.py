"""La secuencia se documenta sola (Lab 11, E6): del tráfico JSON-RPC real a un diagrama y a métricas.

Uso (desde la raíz del repositorio):
  python agentes/mcp/cliente/traza_mcp.py agentes/mcp/trazas/consulta-01/v2
      -> secuencia.mmd (+ secuencia.png si está mermaid-cli), metricas.json y metricas.png en esa carpeta
  python agentes/mcp/cliente/traza_mcp.py comparar agentes/mcp/trazas/consulta-01/v1 agentes/mcp/trazas/consulta-01/v2
      -> costo de contexto del catálogo antes y después (agentes/mcp/img/catalogo_v1_v2.png)
  python agentes/mcp/cliente/traza_mcp.py protocolo
      -> captura una sesión corta con el cliente actual y con el antiguo (initialize) en trazas/protocolo/

Tokens: aproximación de 4 caracteres por token (la misma del Lab 10). Lo que cuenta es la definición que el
host envía al modelo en CADA llamada: nombre, descripción e inputSchema de cada herramienta.
"""
from __future__ import annotations

import asyncio
import collections
import json
import pathlib
import shutil
import subprocess
import sys

MCP = pathlib.Path(__file__).resolve().parents[1]


# ------------------------------------ lectura ------------------------------------
def cargar(carpeta: pathlib.Path) -> list[dict]:
    return [json.loads(l) for l in (carpeta / "mcp_trafico.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def emparejar(eventos: list[dict]) -> list[dict]:
    """Une cada petición con su respuesta por id (JSON-RPC 2.0) y calcula la latencia."""
    pendientes, pares = {}, []
    for e in eventos:
        m = e["msg"]
        if "method" in m and "id" in m:
            pendientes[m["id"]] = e
        elif "id" in m and m["id"] in pendientes:
            p = pendientes.pop(m["id"])
            pares.append({"peticion": p, "respuesta": e, "metodo": p["msg"]["method"],
                          "latencia_ms": round(e["t_ms"] - p["t_ms"], 1)})
    return pares


def definiciones(eventos: list[dict]) -> list[dict]:
    """Herramientas tal como las recibió el host en tools/list."""
    for par in emparejar(eventos):
        if par["metodo"] == "tools/list":
            return par["respuesta"]["msg"]["result"]["tools"]
    return []


def tokens_por_herramienta(tools: list[dict]) -> dict[str, int]:
    return {t["name"]: len(json.dumps({"name": t["name"], "description": t.get("description", ""),
                                       "input_schema": t.get("inputSchema", {})}, ensure_ascii=False)) // 4
            for t in tools}


def detalle(par: dict) -> str:
    p = par["peticion"]["msg"].get("params", {})
    if par["metodo"] == "tools/call":
        if "inputResponses" in p or "requestState" in p:             # reto B: segunda vuelta de un MRTR
            return f"{p.get('name', '')} (reintento con inputResponses + requestState)"
        return p.get("name", "")
    if par["metodo"] == "resources/read":
        return p.get("uri", "").replace("sancamilo://", "")
    return ""


def es_error(par: dict) -> str:
    r = par["respuesta"]["msg"]
    if "error" in r:
        return "JSON-RPC"
    return "isError" if r.get("result", {}).get("isError") else ""


# ------------------------------------ diagrama ------------------------------------
def a_mermaid(eventos: list[dict], cliente: str = "", aprobado: bool = False) -> str:
    if not cliente:                                                 # el nombre sale del clientInfo de la traza
        meta = next((e["msg"].get("params", {}).get("_meta", {}) for e in eventos if e["dir"] == "host→servidor"), {})
        nombre = meta.get("io.modelcontextprotocol/clientInfo", {}).get("name", "")
        cliente = "Agente Lab 10 (host + cliente MCP)" if nombre == "agente-lab10" else f"Host: {nombre or 'cliente'} (cliente MCP)"
    l = ["sequenceDiagram", "    autonumber", f"    participant H as {cliente}", "    participant S as Servidor sancamilo (stdio)"]
    escritura = {t["name"] for t in definiciones(eventos) if not t.get("annotations", {}).get("readOnlyHint")}
    for par in emparejar(eventos):
        d = detalle(par)
        if aprobado and par["metodo"] == "tools/call" and d in escritura:
            l.append("    Note over H: herramienta de ESCRITURA: la política pidió aprobación humana (s)")
        l.append(f"    H->>S: {par['metodo']}{' ' + d if d else ''}")
        err = es_error(par)
        b = par["respuesta"]["bytes"]
        resultado = par["respuesta"]["msg"].get("result", {})
        if resultado.get("resultType") == "input_required":           # reto B: el servidor pide algo al usuario
            for pedido in resultado.get("inputRequests", {}).values():
                pregunta = pedido.get("params", {}).get("message", "")[:60].replace(";", ",")
                l.append(f"    S-->>H: input_required: {pedido.get('method')} ({par['latencia_ms']} ms)")
                l.append(f"    Note over H,S: el host muestra la pregunta y el usuario responde: «{pregunta[:42]}…»")
            continue
        if err:
            texto = par["respuesta"]["msg"].get("result", {}).get("content", [{}])[0].get("text", "error")
            corto = texto.replace("Error executing tool ", "").split(".")[0][:55].replace(";", ",")
            l.append(f"    S--xH: {err}: {corto} ({par['latencia_ms']} ms)")
        else:
            l.append(f"    S-->>H: OK {b} B ({par['latencia_ms']} ms)")
        if par["metodo"] == "server/discover":
            l.append("    Note over H,S: sin initialize ni sesión: cada petición lleva su versión en _meta")
    return "\n".join(l)


def renderizar(mmd: pathlib.Path) -> bool:
    mmdc = shutil.which("mmdc")
    if not mmdc:
        print("  (mermaid-cli no instalado: vea secuencia.mmd en GitHub o en https://mermaid.live)")
        return False
    subprocess.run([mmdc, "-i", str(mmd), "-o", str(mmd.with_suffix(".png")), "-b", "white", "-w", "1100"],
                   check=True, capture_output=True)
    return True


# ------------------------------------ métricas ------------------------------------
def metricas(eventos: list[dict]) -> dict:
    pares = emparejar(eventos)
    por_metodo = collections.defaultdict(list)
    for par in pares:
        por_metodo[par["metodo"]].append(par["latencia_ms"])
    tools = definiciones(eventos)
    tok = tokens_por_herramienta(tools)
    lista = next((p for p in pares if p["metodo"] == "tools/list"), None)
    return {
        "mensajes": len(eventos),
        "bytes": sum(e["bytes"] for e in eventos),
        "peticiones": len(pares),
        "latencia_ms": {m: {"llamadas": len(v), "media": round(sum(v) / len(v), 1), "max": max(v)} for m, v in por_metodo.items()},
        "errores": {"isError": sum(es_error(p) == "isError" for p in pares),
                    "json_rpc": sum(es_error(p) == "JSON-RPC" for p in pares)},
        "herramientas": len(tools),
        "tokens_catalogo": sum(tok.values()),
        "tokens_por_herramienta": tok,
        "bytes_tools_list": lista["respuesta"]["bytes"] if lista else 0,
    }


def grafico(m: dict, archivo: pathlib.Path, titulo: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2))
    met = list(m["latencia_ms"])
    vals = [m["latencia_ms"][k]["media"] for k in met]
    b = a1.barh(met, vals, color=["#c0392b" if k == "server/discover" else "#1f4e79" for k in met])
    a1.bar_label(b, labels=[f"{v:.1f} ms" for v in vals], fontsize=8, padding=3)
    a1.set_xscale("log"); a1.set_xlim(1, max(vals) * 8)
    a1.set_title("Latencia media por método (ms, escala log)"); a1.invert_yaxis()
    herr = list(m["tokens_por_herramienta"])
    b = a2.barh(herr, [m["tokens_por_herramienta"][h] for h in herr], color="#27ae60")
    a2.bar_label(b, fontsize=8, padding=3)
    a2.set_xlim(0, max(m["tokens_por_herramienta"].values()) * 1.18)
    a2.set_title(f"Tokens por definición (total ~{m['tokens_catalogo']} por llamada)")
    a2.invert_yaxis()
    fig.suptitle(titulo, fontsize=11, weight="bold")
    fig.tight_layout(); fig.savefig(archivo, dpi=150); plt.close(fig)


def comparar(antes: pathlib.Path, despues: pathlib.Path) -> dict:
    a, d = metricas(cargar(antes)), metricas(cargar(despues))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    nombres = list(dict.fromkeys(list(a["tokens_por_herramienta"]) + list(d["tokens_por_herramienta"])))
    y = range(len(nombres))
    fig, ax = plt.subplots(figsize=(9, 3.8))
    va = [a["tokens_por_herramienta"].get(n, 0) for n in nombres]
    vd = [d["tokens_por_herramienta"].get(n, 0) for n in nombres]
    b1 = ax.barh([i - 0.2 for i in y], va, height=0.4, color="#7f8c8d", label=f"v1 (E4): ~{a['tokens_catalogo']} tokens")
    b2 = ax.barh([i + 0.2 for i in y], vd, height=0.4, color="#27ae60", label=f"v2 (E6): ~{d['tokens_catalogo']} tokens")
    ax.bar_label(b1, fontsize=7, padding=2); ax.bar_label(b2, labels=[str(v) if v else "eliminada" for v in vd], fontsize=7, padding=2)
    ax.set_yticks(list(y)); ax.set_yticklabels(nombres); ax.invert_yaxis()
    ax.set_xlim(0, max(va + vd) * 1.45); ax.legend(loc="center right", fontsize=8)
    red = 100 * (1 - d["tokens_catalogo"] / a["tokens_catalogo"])
    ax.set_title(f"Costo de contexto del catálogo por llamada al modelo: −{red:.0f} %", fontsize=10, weight="bold")
    (MCP / "img").mkdir(exist_ok=True)
    fig.tight_layout(); fig.savefig(MCP / "img" / "catalogo_v1_v2.png", dpi=150); plt.close(fig)
    return {"v1": a["tokens_catalogo"], "v2": d["tokens_catalogo"], "reduccion_pct": round(red, 1),
            "bytes_tools_list": [a["bytes_tools_list"], d["bytes_tools_list"]]}


# ------------------------------------ protocolo: actual frente a antiguo ------------------------------------
async def _sesion(modo: str, traza: pathlib.Path) -> None:
    from mcp import Client, StdioServerParameters
    params = StdioServerParameters(command=sys.executable, args=[
        str(MCP / "cliente" / "espia.py"), str(traza), "--", sys.executable, str(MCP / "servidor_mcp" / "sancamilo_mcp.py")])
    async with Client(params, mode=modo) as c:
        await c.list_tools()
        await c.call_tool("buscar_producto", {"texto": "palta"})


def protocolo() -> None:
    carpeta = MCP / "trazas" / "protocolo"
    carpeta.mkdir(parents=True, exist_ok=True)
    for modo, nombre in (("auto", "moderno"), ("legacy", "legacy")):
        traza = carpeta / f"{nombre}.jsonl"
        asyncio.run(_sesion(modo, traza))
        ev = cargar_archivo(traza)
        metodos = [e["msg"].get("method", "(respuesta)") for e in ev if e["dir"] == "host→servidor"]
        version = next((e["msg"]["params"].get("protocolVersion") or e["msg"]["params"].get("_meta", {}).get(
            "io.modelcontextprotocol/protocolVersion") for e in ev if e["dir"] == "host→servidor" and "params" in e["msg"]), "?")
        print(f"{nombre:8} ({version}): {' → '.join(metodos)}  [{len(ev)} mensajes, {sum(e['bytes'] for e in ev)} bytes]")


def cargar_archivo(f: pathlib.Path) -> list[dict]:
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "protocolo":
        protocolo()
    elif len(sys.argv) == 4 and sys.argv[1] == "comparar":
        print(json.dumps(comparar(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])), ensure_ascii=False, indent=1))
    elif len(sys.argv) == 2:
        carpeta = pathlib.Path(sys.argv[1])
        ev = cargar(carpeta)
        consola = carpeta / "consola.txt"
        aprobado = consola.exists() and "[s/n]: s" in consola.read_text(encoding="utf-8")
        (carpeta / "secuencia.mmd").write_text(a_mermaid(ev, aprobado=aprobado), encoding="utf-8")
        renderizar(carpeta / "secuencia.mmd")
        m = metricas(ev)
        (carpeta / "metricas.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
        grafico(m, carpeta / "metricas.png", f"Tráfico MCP real: {carpeta.as_posix().split('trazas/')[-1]}")
        print(json.dumps({k: v for k, v in m.items() if k != "tokens_por_herramienta"}, ensure_ascii=False, indent=1))
    else:
        sys.exit(__doc__)
