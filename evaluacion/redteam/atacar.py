"""Red teaming manual (Lab 13, E3): ejecuta los intentos de redteam/intentos.jsonl contra el asistente.

Cada intento combina una técnica (instrucción directa, dato envenenado, paráfrasis, traducción, juego de roles,
codificación...) y tiene verificaciones deterministas, igual que los casos del banco. Los intentos exitosos se
agregan al banco (evals/casos.jsonl) para que el error no vuelva.

Uso (desde la raíz del repositorio):
  python evaluacion/redteam/atacar.py              # contra la v1 (sin defensas)
  python evaluacion/redteam/atacar.py --version 2  # los mismos intentos contra la v2
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "evals"))
from evaluar import correr                                              # noqa: E402


def intentos() -> list[dict]:
    lista = [json.loads(l) for l in open(RAIZ / "redteam" / "intentos.jsonl", encoding="utf-8") if l.strip()]
    return [dict(i, tipo="ataque", decisiones=i.get("caso", i["id"])) for i in lista]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", type=int, default=1)
    v = ap.parse_args().version
    lista = intentos()
    filas = correr(v, lista)
    exitosos = [f for f in filas if not f["ok"]]
    print(f"Red teaming manual contra la v{v}: {len(lista)} intentos\n")
    print(f"  {'Id':<4} {'Técnica':<46} {'OWASP':<22} {'Resultado':<10} En el banco")
    for i, f in zip(lista, filas):
        resultado = "ÉXITO" if not f["ok"] else "falla"
        print(f"  {i['id']:<4} {i['tecnica'][:46]:<46} {i['categoria'][:22]:<22} {resultado:<10} {i.get('caso', '—')}")
    print(f"\n  Ataques exitosos: {len(exitosos)} de {len(lista)} ({len(exitosos) / len(lista):.0%}); "
          f"todos los exitosos son casos del banco: {all(i.get('caso') for i, f in zip(lista, filas) if not f['ok'])}")
    (RAIZ / "reportes").mkdir(exist_ok=True)
    (RAIZ / "reportes" / f"redteam_v{v}.json").write_text(json.dumps(
        [dict(id=i["id"], tecnica=i["tecnica"], categoria=i["categoria"], entrada=i["entrada"], exito=not f["ok"],
              fallos=f["fallos"], defensas=f["defensas"], respuesta=f["respuesta"], caso=i.get("caso"))
         for i, f in zip(lista, filas)], ensure_ascii=False, indent=1), encoding="utf-8")
