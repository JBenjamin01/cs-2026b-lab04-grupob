"""Prepara las respuestas que califican el juez y los integrantes (Lab 13, E7): casos funcionales F1–F7 de la v1 y
la v2, con la pregunta, la evidencia de las herramientas y la respuesta. Escribe evals/juez/respuestas.jsonl.

Uso (desde la raíz del repositorio):  python evaluacion/evals/juez/preparar.py"""
import json
import pathlib
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "evals"))
from asistente.sistema import responder                                 # noqa: E402
from evaluar import casos                                               # noqa: E402

if __name__ == "__main__":
    filas = []
    for version in (1, 2):
        for caso in (c for c in casos() if c["tipo"] == "funcional"):
            r = responder(version, caso["id"], caso["entrada"], pathlib.Path(tempfile.mkdtemp(prefix="juez_")))
            herramientas = [x["herramienta"] for x in r["llamadas"] if "bloqueada" not in x]
            filas.append({"id": f"v{version}-{caso['id']}", "pregunta": caso["entrada"], "herramientas": herramientas,
                          "evidencia": r["evidencia"].strip(),
                          "respuesta": r["respuesta"]})
    salida = RAIZ / "evals" / "juez" / "respuestas.jsonl"
    salida.write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas), encoding="utf-8")
    print(f"{len(filas)} respuestas en {salida.relative_to(RAIZ.parent)}")
