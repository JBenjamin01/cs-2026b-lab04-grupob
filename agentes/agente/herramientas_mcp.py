"""Herramientas del agente servidas por MCP (Lab 11, E4): patrón Adapter del Lab 07.

El núcleo ReAct del Lab 10 espera un objeto con `catalogo()` y una función por herramienta. Este adaptador
ofrece esa misma interfaz, pero cada llamada viaja como JSON-RPC a un servidor MCP (cliente oficial `mcp`
v2). Así el núcleo, el contrato y la política NO cambian: solo cambia de dónde salen las herramientas.

El núcleo es síncrono y el cliente MCP es asíncrono: el cliente vive en un hilo con su propio bucle de
eventos y una sola tarea, que atiende las peticiones de una cola (anyio exige entrar y salir del cliente en
la misma tarea).

Reto B (MRTR): si se pasa `confirmar(mensaje) -> bool`, el cliente declara la capacidad elicitation y responde
las preguntas que el servidor devuelve como input_required (por ejemplo, confirmar un pedido borrador).
"""
from __future__ import annotations

import asyncio
import json
import threading

from mcp import Client


class HerramientasMCP:
    def __init__(self, servidor, exponer_recursos: bool = True, cliente: str = "agente-lab10", confirmar=None):
        self._servidor, self._exponer_recursos, self._confirmar = servidor, exponer_recursos, confirmar
        self._nombre_cliente = cliente
        self._tools: dict = {}
        self._cola: asyncio.Queue | None = None
        self._listo, self._error = threading.Event(), None
        self._bucle = asyncio.new_event_loop()
        self._hilo = threading.Thread(target=self._bucle.run_until_complete, args=(self._servir(),), daemon=True)
        self._hilo.start()
        self._listo.wait(timeout=60)
        if self._error:
            raise RuntimeError(f"No se pudo conectar con el servidor MCP: {self._error}")
        self._tools = {t.name: t for t in self._llamar(lambda c: c.list_tools()).tools}   # descubrimiento

    # ---------------- conexión (una sola tarea dueña del cliente) ----------------
    async def _servir(self) -> None:
        from mcp.types import ElicitResult, Implementation
        self._cola = asyncio.Queue()

        async def responder(contexto, params):            # reto B: el humano responde la pregunta del servidor
            ok = self._confirmar(params.message)
            return ElicitResult(action="accept", content={"confirmar": bool(ok)})
        try:
            async with Client(self._servidor, client_info=Implementation(name=self._nombre_cliente, version="1.1"),
                              elicitation_callback=responder if self._confirmar else None) as c:
                self.protocolo = c.protocol_version
                self._listo.set()
                while True:
                    trabajo = await self._cola.get()
                    if trabajo is None:
                        break
                    funcion, futuro = trabajo
                    try:
                        futuro.set_result(await funcion(c))
                    except Exception as e:                          # el error vuelve al hilo del agente
                        futuro.set_exception(e)
        except Exception as e:
            self._error = e
            self._listo.set()

    def _llamar(self, funcion):
        futuro = self._bucle.create_future()
        self._bucle.call_soon_threadsafe(self._cola.put_nowait, (funcion, futuro))
        evento, caja = threading.Event(), {}

        def _fin(f):
            caja["f"] = f
            evento.set()
        self._bucle.call_soon_threadsafe(futuro.add_done_callback, _fin)
        evento.wait(timeout=120)
        return caja["f"].result()

    def cerrar(self) -> None:
        if self._hilo.is_alive():
            self._bucle.call_soon_threadsafe(self._cola.put_nowait, None)
            self._hilo.join(timeout=30)

    # ---------------- interfaz que espera el núcleo del Lab 10 ----------------
    def catalogo(self) -> dict:
        cat = {n: f"{t.description.strip()} Parámetros: {json.dumps(t.input_schema.get('properties', {}), ensure_ascii=False)}"
               for n, t in self._tools.items()}
        if self._exponer_recursos:          # decisión del HOST: los recursos los controla la aplicación
            cat["leer_recurso"] = ("Lee un recurso MCP por URI, por ejemplo sancamilo://mercados/SAN_CAMILO o "
                                   "sancamilo://adr/006. Parámetros: uri")
        return cat

    def herramientas_de_escritura(self) -> set:
        """Las anotaciones son PISTAS del servidor, no garantías: úselas solo con servidores de confianza."""
        return {n for n, t in self._tools.items() if not (t.annotations and t.annotations.read_only_hint)}

    def leer_recurso(self, uri: str) -> str:
        try:
            r = self._llamar(lambda c: c.read_resource(uri))
        except Exception as e:                                      # error de protocolo (JSON-RPC)
            return f"ERROR: {e}"
        return "\n".join(getattr(c, "text", "") for c in r.contents)

    def __getattr__(self, nombre):
        if nombre.startswith("_") or nombre not in self.__dict__.get("_tools", {}):
            raise AttributeError(nombre)

        def invocar(**args):
            r = self._llamar(lambda c: c.call_tool(nombre, args))
            if r.structured_content is not None:
                cuerpo = json.dumps(r.structured_content, ensure_ascii=False)
            else:
                cuerpo = " ".join(getattr(c, "text", "") for c in r.content)
            return ("ERROR: " if r.is_error else "") + cuerpo
        return invocar
