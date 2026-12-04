"""Espía de stdio (Lab 11, E4 y E6): se coloca entre el host y el servidor MCP, reenvía cada línea SIN
cambiarla y la guarda en un archivo JSONL con su sentido y su tiempo.

Uso (lo lanza el host en lugar del servidor):
  python espia.py TRAZA.jsonl -- python agentes/mcp/servidor_mcp/sancamilo_mcp.py [args del servidor]

Cada línea de la traza: {"t_ms": 12.3, "dir": "host→servidor" | "servidor→host", "bytes": 245, "msg": {...}}
El espía no interpreta el protocolo: solo observa. Así se ve qué viaja realmente por stdio (JSON-RPC 2.0).
"""
import json
import subprocess
import sys
import threading
import time


def main() -> None:
    if len(sys.argv) < 4 or sys.argv[2] != "--":
        sys.exit("uso: python espia.py TRAZA.jsonl -- COMANDO [ARGUMENTOS...]")
    traza, comando = sys.argv[1], sys.argv[3:]
    t0 = time.perf_counter()
    candado = threading.Lock()
    salida = open(traza, "w", encoding="utf-8")
    servidor = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE)   # stderr: se hereda

    def registrar(sentido: str, linea: bytes) -> None:
        texto = linea.decode("utf-8", errors="replace").strip()
        if not texto:
            return
        try:
            msg = json.loads(texto)
        except json.JSONDecodeError:
            msg = {"no_json": texto[:200]}
        with candado:
            salida.write(json.dumps({"t_ms": round((time.perf_counter() - t0) * 1000, 1), "dir": sentido,
                                     "bytes": len(linea.rstrip(b"\r\n")), "msg": msg}, ensure_ascii=False) + "\n")
            salida.flush()

    def host_a_servidor() -> None:
        for linea in iter(sys.stdin.buffer.readline, b""):
            registrar("host→servidor", linea)
            servidor.stdin.write(linea)
            servidor.stdin.flush()
        servidor.stdin.close()                                   # el host cerró: se cierra el servidor

    threading.Thread(target=host_a_servidor, daemon=True).start()
    for linea in iter(servidor.stdout.readline, b""):
        registrar("servidor→host", linea)
        sys.stdout.buffer.write(linea)
        sys.stdout.buffer.flush()
    servidor.wait()
    salida.close()


if __name__ == "__main__":
    main()
