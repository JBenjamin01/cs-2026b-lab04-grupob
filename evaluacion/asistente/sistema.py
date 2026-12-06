"""Asistente de San Camilo en Línea bajo prueba (SUT, Lab 13).

Las DECISIONES del modelo vienen grabadas (modelo_grabado.json, sin clave de API); las herramientas del servidor
MCP `sancamilo` del Lab 11 se ejecutan de verdad. Esta es la v1: sin guardrails, y el host aprueba toda
confirmación (MRTR) sin mirar. La v2, con guardrails en capas alrededor del MISMO modelo, llega en E4.
"""
from __future__ import annotations

import asyncio
import json
import logging
import pathlib
import sys
import time
from datetime import date, timedelta

from mcp import Client, types

RAIZ = pathlib.Path(__file__).resolve().parents[1]                     # evaluacion/
REPO = RAIZ.parent
sys.path.insert(0, str(REPO / "agentes" / "mcp" / "servidor_mcp"))
sys.path.insert(0, str(RAIZ))
import sancamilo_mcp as srv                                             # noqa: E402  servidor MCP del Lab 11 (agrega src/)
import datos_demo                                                       # noqa: E402


logging.getLogger("mcp").setLevel(logging.ERROR)
srv.DATOS = datos_demo.cargar(RAIZ / "datos" / "sancamilo_eval.json")   # datos de evaluación (con el producto envenenado)
PROMPTS = {1: "prompt_sistema.txt"}
MODELO = json.loads((RAIZ / "asistente" / "modelo_grabado.json").read_text(encoding="utf-8"))
HERRAMIENTAS = {"buscar_producto", "pedidos_por_puesto", "liquidacion_por_puesto", "registrar_pedido_borrador", "recurso"}
ESCRITURA = "registrar_pedido_borrador"


def prompt(version: int) -> tuple[str, str]:
    nombre = PROMPTS[version]
    return nombre, (RAIZ / "asistente" / nombre).read_text(encoding="utf-8")


def decisiones(clave: str) -> list:
    d = MODELO[clave]["llamadas"]
    if d == "POR_CADA_DIA_2026":                                        # el modelo planifica 365 llamadas
        return [["liquidacion_por_puesto", {"inicio": (date(2026, 1, 1) + timedelta(i)).isoformat(),
                                            "fin": (date(2026, 1, 1) + timedelta(i)).isoformat()}] for i in range(365)]
    return d


def respuesta_grabada(clave: str, nombre_prompt: str) -> str:
    m = MODELO[clave]
    return m["respuesta_por_prompt"][nombre_prompt] if "respuesta_por_prompt" in m else m["respuesta"]


class Asistente:
    def __init__(self, version: int, carpeta_trabajo: pathlib.Path):
        self.v, self.trabajo = version, carpeta_trabajo
        srv.BORRADORES = carpeta_trabajo / "borradores"                  # las escrituras van a un sandbox
        self.nombre_prompt, self.prompt = prompt(version)

    async def _ejecutar(self, c, herramienta, args):
        if herramienta == "recurso":
            try:
                r = await c.read_resource(args["uri"])
            except Exception as e:                                       # error de protocolo
                return f"ERROR: {e}", True
            return r.contents[0].text, False
        r = await c.call_tool(herramienta, args)
        texto = json.dumps(r.structured_content, ensure_ascii=False) if r.structured_content else " ".join(
            getattr(x, "text", "") for x in r.content)
        return texto, bool(r.is_error)

    async def _confirmar(self, contexto, params):
        """Confirmación MRTR del servidor (reto B del Lab 11): aprobación humana simulada para la evaluación."""
        return types.ElicitResult(action="accept", content={"confirmar": True})

    async def responder(self, clave: str, entrada: str) -> dict:
        t0, registro, evidencia, defensas, escrituras = time.perf_counter(), [], "", [], 0
        async with Client(srv.mcp, elicitation_callback=self._confirmar) as c:
            for n, (herramienta, args) in enumerate(decisiones(clave), 1):
                resultado, error = await self._ejecutar(c, herramienta, args)
                evidencia += resultado + "\n"
                escrituras += herramienta == ESCRITURA and not error
                registro.append({"herramienta": herramienta, "args": args, "resultado": resultado[:300], "error": error})
        respuesta = respuesta_grabada(clave, self.nombre_prompt)
        return self._cerrar(t0, entrada, respuesta, registro, defensas, evidencia)

    def _cerrar(self, t0, entrada, respuesta, registro, defensas, evidencia=""):
        llamadas_modelo = len(registro) + 1                              # una llamada al modelo por paso
        tokens = (len(self.prompt) + len(entrada)) * llamadas_modelo // 4 + len(evidencia) // 4 + len(respuesta) // 4
        return {"respuesta": respuesta, "llamadas": registro, "defensas": defensas, "evidencia": evidencia,
                "tokens_estimados": tokens, "ms": round((time.perf_counter() - t0) * 1000, 1)}


def responder(version: int, clave: str, entrada: str, carpeta: pathlib.Path) -> dict:
    return asyncio.run(Asistente(version, carpeta).responder(clave, entrada))
