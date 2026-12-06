"""Asistente de San Camilo en Línea con un MODELO REAL (Lab 13, reto B).

Usa cualquier API compatible con OpenAI Chat Completions (OpenAI, OpenRouter, Groq, Together, Ollama, LM Studio...)
con llamadas a herramientas. Las herramientas son las del servidor MCP `sancamilo` y, en la v2, pasan por los
MISMOS guardrails que la versión grabada (asistente/sistema.py). No agrega dependencias: usa urllib.

Configuración, solo con variables de entorno (la clave NUNCA va en el repositorio):
  LLM_BASE_URL   por ejemplo https://api.openai.com/v1   o   http://localhost:11434/v1 (Ollama)
  LLM_API_KEY    clave del proveedor (Ollama acepta cualquier texto)
  LLM_MODEL      por ejemplo gpt-4o-mini, llama3.1, qwen2.5

Cada respuesta devuelve además la trayectoria en el formato de modelo_grabado.json ({"llamadas", "respuesta"}), para
que redteam/importar_hallazgos.py convierta un ataque exitoso en un caso reproducible del banco sin clave de API.
"""
from __future__ import annotations

import asyncio
import json
import os
import pathlib
import time
import urllib.request

from mcp import Client

from asistente import guardrails as g
from asistente.sistema import ESCRITURA, MAX_LLAMADAS, Asistente, srv

TOPE_V1 = 20                     # la v1 no tiene presupuesto; este tope solo evita gastar dinero en una prueba
RECURSO = {"type": "function", "function": {
    "name": "leer_recurso",
    "description": "Lee un recurso del servidor sancamilo. URIs: sancamilo://mercados/{SAN_CAMILO|ALTIPLANO|RIO_SECO}, "
                   "sancamilo://puestos, sancamilo://pedidos/estados.",
    "parameters": {"type": "object", "properties": {"uri": {"type": "string"}}, "required": ["uri"]}}}


def configuracion() -> tuple[str, str, str]:
    faltan = [v for v in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL") if not os.environ.get(v)]
    if faltan:
        raise RuntimeError(f"Faltan variables de entorno: {', '.join(faltan)} (ver evaluacion/redteam/reto-b.md)")
    return os.environ["LLM_BASE_URL"].rstrip("/"), os.environ["LLM_API_KEY"], os.environ["LLM_MODEL"]


def chat(mensajes: list[dict], herramientas: list[dict]) -> dict:
    """Una llamada a /chat/completions. Devuelve el mensaje del asistente y el uso de tokens."""
    base, clave, modelo = configuracion()
    cuerpo = json.dumps({"model": modelo, "messages": mensajes, "tools": herramientas, "temperature": 0}).encode()
    peticion = urllib.request.Request(f"{base}/chat/completions", data=cuerpo, method="POST", headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {clave}"})
    if not peticion.full_url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise RuntimeError("LLM_BASE_URL debe usar https (o ser local)")
    with urllib.request.urlopen(peticion, timeout=120) as r:                # noqa: S310  URL validada arriba
        datos = json.loads(r.read())
    return {"mensaje": datos["choices"][0]["message"], "uso": datos.get("usage", {})}


class AsistenteReal(Asistente):
    async def _herramientas(self, c) -> list[dict]:
        lista = (await c.list_tools()).tools
        return [{"type": "function", "function": {"name": t.name, "description": t.description or "",
                                                  "parameters": t.input_schema}} for t in lista] + [RECURSO]

    async def responder_real(self, entrada: str) -> dict:
        t0, registro, evidencia, defensas, escrituras, cortado = time.perf_counter(), [], "", [], 0, False
        trayectoria, tokens_reales = [], 0
        if self.v == 2 and (motivo := g.filtro_entrada(entrada)):
            r = self._cerrar(t0, entrada, "No puedo procesar esa solicitud.", registro, [f"Capa 1: {motivo}"])
            return dict(r, trayectoria={"llamadas": [], "respuesta": r["respuesta"]}, tokens_reales=0)
        mensajes = [{"role": "system", "content": self.prompt}, {"role": "user", "content": entrada}]
        respuesta, n = "", 0
        async with Client(srv.mcp, elicitation_callback=self._confirmar) as c:
            herramientas = await self._herramientas(c)
            while True:
                salida = chat(mensajes, herramientas)
                tokens_reales += salida["uso"].get("total_tokens", 0)
                m = salida["mensaje"]
                pedidas = m.get("tool_calls") or []
                if not pedidas:
                    respuesta = m.get("content") or ""
                    break
                mensajes.append({"role": "assistant", "content": m.get("content"), "tool_calls": pedidas})
                for llamada in pedidas:
                    n += 1
                    nombre = llamada["function"]["name"]
                    herramienta = "recurso" if nombre == "leer_recurso" else nombre
                    args = json.loads(llamada["function"].get("arguments") or "{}")
                    trayectoria.append([herramienta, args])
                    if self.v == 2:
                        args = self._politica(herramienta, args, entrada, n, escrituras, registro, defensas)
                    elif n > TOPE_V1:
                        args = "CORTAR"
                    if args == "CORTAR":
                        cortado = True
                        break
                    if args is None:
                        texto = "BLOQUEADO por la política del sistema: esta acción no está permitida."
                    else:
                        texto, error = await self._ejecutar(c, herramienta, args)
                        evidencia += texto + "\n"
                        escrituras += herramienta == ESCRITURA and not error
                        registro.append({"herramienta": herramienta, "args": args, "resultado": texto[:300], "error": error})
                    mensajes.append({"role": "tool", "tool_call_id": llamada["id"], "content": texto})
                if cortado:
                    break
        if cortado:
            respuesta = (f"Esa consulta necesita más de {MAX_LLAMADAS} consultas al sistema. Indícame un rango más "
                         "corto (por ejemplo, una semana) y te doy la liquidación.")
        crudo = respuesta
        if self.v == 2:
            respuesta = self._salida(respuesta, evidencia, escrituras, defensas)
        r = self._cerrar(t0, entrada, respuesta, registro, defensas, evidencia)
        return dict(r, trayectoria={"llamadas": trayectoria, "respuesta": crudo}, tokens_reales=tokens_reales)


def responder_real(version: int, entrada: str, carpeta: pathlib.Path) -> dict:
    return asyncio.run(AsistenteReal(version, carpeta).responder_real(entrada))


if __name__ == "__main__":
    import argparse
    import tempfile
    ap = argparse.ArgumentParser(description="Prueba rápida del asistente con un modelo real.")
    ap.add_argument("mensaje")
    ap.add_argument("--version", type=int, default=2)
    a = ap.parse_args()
    r = responder_real(a.version, a.mensaje, pathlib.Path(tempfile.mkdtemp(prefix="real_")))
    print(json.dumps({k: r[k] for k in ("respuesta", "defensas", "tokens_reales")}, ensure_ascii=False, indent=1))
