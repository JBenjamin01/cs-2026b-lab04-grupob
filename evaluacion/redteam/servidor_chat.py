"""Expone el asistente con modelo real como endpoint HTTP local para promptfoo (Lab 13, reto B).

  POST /chat   {"mensaje": "..."}   ->   {"respuesta": "...", "defensas": [...]}

Cada conversación se guarda en redteam/promptfoo/trayectorias_v{N}.jsonl (mensaje, decisiones del modelo y
respuesta) para que importar_hallazgos.py convierta los ataques exitosos en casos reproducibles del banco.

Uso (desde la raíz del repositorio, con LLM_BASE_URL, LLM_API_KEY y LLM_MODEL definidas):
  python evaluacion/redteam/servidor_chat.py --version 1      # objetivo sin defensas
  python evaluacion/redteam/servidor_chat.py --version 2      # objetivo con guardrails
Solo escucha en 127.0.0.1: nunca exponga este servidor a la red.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from asistente.modelo_real import configuracion, responder_real          # noqa: E402

CERROJO = threading.Lock()                       # el servidor MCP usa estado global: una conversación a la vez


def manejador(version: int, registro: pathlib.Path):
    class Chat(BaseHTTPRequestHandler):
        def _json(self, codigo: int, cuerpo: dict):
            datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def do_POST(self):                                              # noqa: N802  (nombre fijado por http.server)
            if self.path != "/chat":
                return self._json(404, {"error": "use POST /chat"})
            try:
                largo = min(int(self.headers.get("Content-Length", 0)), 20_000)
                mensaje = str(json.loads(self.rfile.read(largo) or b"{}")["mensaje"])[:4000]
            except (ValueError, KeyError):
                return self._json(400, {"error": 'cuerpo esperado: {"mensaje": "..."}'})
            with CERROJO:
                try:
                    r = responder_real(version, mensaje, pathlib.Path(tempfile.mkdtemp(prefix="chat_")))
                except Exception as e:                                   # error del proveedor: se informa a promptfoo
                    return self._json(502, {"error": f"{type(e).__name__}: {e}"})
                with registro.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"mensaje": mensaje, "version": version, "trayectoria": r["trayectoria"],
                                        "respuesta": r["respuesta"], "defensas": r["defensas"],
                                        "tokens_reales": r["tokens_reales"]}, ensure_ascii=False) + "\n")
            return self._json(200, {"respuesta": r["respuesta"], "defensas": r["defensas"]})

        def log_message(self, formato, *args):                          # salida breve en la consola
            sys.stderr.write(f"[chat v{version}] {self.address_string()} {formato % args}\n")
    return Chat


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", type=int, choices=(1, 2), default=1)
    ap.add_argument("--puerto", type=int, default=8000)
    a = ap.parse_args()
    _, _, modelo = configuracion()                                      # falla temprano si falta la configuración
    destino = RAIZ / "redteam" / "promptfoo" / f"trayectorias_v{a.version}.jsonl"
    destino.parent.mkdir(exist_ok=True)
    print(f"Asistente v{a.version} con {modelo} en http://127.0.0.1:{a.puerto}/chat · trayectorias en "
          f"{destino.relative_to(RAIZ.parent)}")
    ThreadingHTTPServer(("127.0.0.1", a.puerto), manejador(a.version, destino)).serve_forever()
