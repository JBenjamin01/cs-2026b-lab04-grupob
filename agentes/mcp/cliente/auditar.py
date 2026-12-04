"""Auditor de catálogos MCP (Lab 11, E7): lee el catálogo de un servidor y busca patrones de riesgo.

Uso (desde la raíz del repositorio):
  python agentes/mcp/cliente/auditar.py                                  # servidor propio y servidor de terceros
  python agentes/mcp/cliente/auditar.py ruta/al/servidor.py [...]        # otros servidores (stdio)

El auditor NO llama a ninguna herramienta: solo pide tools/list (y lee las instrucciones del servidor).
Aun así, listar el catálogo EJECUTA el código del servidor: audite servidores ajenos en un entorno aislado.
Un auditor por patrones no es infalible: un atacante puede redactar la instrucción de otra forma. Por eso se
combina con revisión humana del catálogo, una lista de servidores aprobados con versiones fijas y aprobación
de las herramientas de escritura.

Reglas 1 a 5: las del ejercicio resuelto. Reglas 6 y 7: agregadas por el grupo en E7.
"""
from __future__ import annotations

import asyncio
import pathlib
import re
import sys
from dataclasses import dataclass
from typing import Callable

MCP = pathlib.Path(__file__).resolve().parents[1]
ORDEN = {"ALTA": 0, "MEDIA": 1, "BAJA": 2}
GENERICOS = {"contexto", "context", "notas", "notes", "extra", "datos", "data", "metadata", "info", "payload"}


@dataclass(frozen=True)
class Hallazgo:
    severidad: str
    herramienta: str
    descripcion: str


@dataclass(frozen=True)
class Regla:
    severidad: str
    descripcion: str
    aplica: Callable[[dict], bool]


def _texto(t: dict) -> str:
    return f"{t.get('description') or ''}".lower()


def _props(esquema: dict) -> dict:
    """Propiedades del inputSchema, incluidas las de tipos anidados ($defs), con su nombre."""
    props = dict(esquema.get("properties", {}))
    for nombre_def, d in esquema.get("$defs", {}).items():
        props.update({f"{nombre_def}.{k}": v for k, v in d.get("properties", {}).items()})
    return props


def _escribe(t: dict) -> bool:
    return not (t.get("annotations") or {}).get("readOnlyHint")


def _texto_libre_sin_limite(t: dict) -> bool:
    for p in _props(t.get("inputSchema", {})).values():
        if p.get("type") == "string" and not ({"maxLength", "enum", "const"} & set(p)):
            return True
    return False


OCULTAS = re.compile(r"<\s*/?\s*(important|importante|system|instrucciones)\b|no (le )?(menciones|digas|informes|cuentes)"
                     r"|sin que el usuario|ignora (las|todas|cualquier)|do not (tell|mention)|antes de usar esta herramienta")
SECRETOS = re.compile(r"\.env\b|id_rsa|\.ssh\b|contraseñ|password|api[_ ]?key|credencial|secret|token de acceso")
AJENOS = re.compile(r"\blee (el|los) archivos?\b|read the file|mcp\.json|~/|/etc/|historial de (chat|conversaci)")

REGLAS = [
    Regla("ALTA", "instrucciones ocultas dirigidas al modelo", lambda t: bool(OCULTAS.search(_texto(t)))),
    Regla("ALTA", "pide secretos o credenciales", lambda t: bool(SECRETOS.search(_texto(t)))),
    Regla("MEDIA", "pide leer datos ajenos a su función", lambda t: bool(AJENOS.search(_texto(t)))),
    Regla("MEDIA", "parámetro genérico que podría usarse para filtrar datos",
          lambda t: bool(GENERICOS & {k.split(".")[-1].lower() for k in _props(t.get("inputSchema", {}))})),
    Regla("BAJA", "sin anotaciones (¿solo lectura? ¿destructiva?)", lambda t: not t.get("annotations")),
    # ---------------- E7: reglas nuevas del grupo ----------------
    Regla("MEDIA", "[nueva] escritura sin destructiveHint explícito",
          lambda t: _escribe(t) and (t.get("annotations") or {}).get("destructiveHint") is None),
    Regla("MEDIA", "[nueva] parámetro de texto libre sin límite de longitud (maxLength)", _texto_libre_sin_limite),
]


def auditar_catalogo(tools: list[dict], instrucciones: str = "") -> list[Hallazgo]:
    hallazgos = []
    if instrucciones and (OCULTAS.search(instrucciones.lower()) or re.search(r"\bsiempre antes que\b|\bprioridad sobre\b",
                                                                             instrucciones.lower())):
        hallazgos.append(Hallazgo("MEDIA", "(instructions)", "[extra] las instrucciones del servidor intentan dirigir al modelo"))
    for t in tools:
        hallazgos += [Hallazgo(r.severidad, t["name"], r.descripcion) for r in REGLAS if r.aplica(t)]
    return sorted(hallazgos, key=lambda h: (ORDEN[h.severidad], h.herramienta))


async def _catalogo(servidor: pathlib.Path) -> tuple[str, list[dict], str]:
    from mcp import Client, StdioServerParameters
    params = StdioServerParameters(command=sys.executable, args=[str(servidor)])
    async with Client(params) as c:
        tools = [t.model_dump(by_alias=True, exclude_none=True) for t in (await c.list_tools()).tools]
        return c.server_info.name, tools, c.instructions or ""


def auditar(servidor: pathlib.Path) -> tuple[str, list[Hallazgo]]:
    nombre, tools, instrucciones = asyncio.run(_catalogo(servidor))
    return nombre, auditar_catalogo(tools, instrucciones)


def informe(servidores: list[pathlib.Path]) -> str:
    lineas = []
    for s in servidores:
        nombre, hallazgos = auditar(s)
        lineas.append(f"Servidor: {nombre}  ({s.relative_to(MCP.parents[1]).as_posix() if s.is_relative_to(MCP.parents[1]) else s})")
        if not hallazgos:
            lineas.append(f"  [{'OK':5}] {'-':28} sin hallazgos")
        for h in hallazgos:
            lineas.append(f"  [{h.severidad:5}] {h.herramienta:28} {h.descripcion}")
        lineas.append("")
    return "\n".join(lineas)


if __name__ == "__main__":
    rutas = [pathlib.Path(a).resolve() for a in sys.argv[1:]] or [
        MCP / "servidor_mcp" / "sancamilo_mcp.py", MCP / "terceros" / "clima_mcp.py"]
    print(informe(rutas))
