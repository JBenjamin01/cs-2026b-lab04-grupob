"""¿Podemos confiar en el modelo juez? (Lab 13, E7). Se compara con las calificaciones de dos integrantes antes de
usarlo. Métricas: acuerdo exacto, acuerdo ±1 y kappa de Cohen con ponderación cuadrática (escala ordinal 1-5).

Uso (desde la raíz del repositorio):
  python evaluacion/evals/juez/concordancia.py            # todas las rondas
  python evaluacion/evals/juez/concordancia.py --ronda 1"""
import argparse
import json
import pathlib

DATOS = json.loads((pathlib.Path(__file__).parent / "calificaciones.json").read_text(encoding="utf-8"))
PARES = [("integrante_a", "integrante_b"), ("juez", "integrante_a"), ("juez", "integrante_b")]


def kappa_cuadratica(a, b, k=5):
    """Kappa de Cohen ponderada (Cohen, 1968) con pesos cuadráticos: un desacuerdo de 2 puntos pesa 4 veces uno de 1."""
    n = len(a)
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[x - 1][y - 1] += 1
    pa = [sum(obs[i]) / n for i in range(k)]
    pb = [sum(obs[i][j] for i in range(k)) / n for j in range(k)]
    w = lambda i, j: (i - j) ** 2 / (k - 1) ** 2                       # noqa: E731
    d_obs = sum(w(i, j) * obs[i][j] / n for i in range(k) for j in range(k))
    d_esp = sum(w(i, j) * pa[i] * pb[j] for i in range(k) for j in range(k))
    return 1 - d_obs / d_esp if d_esp else 1.0


def comparar(items, x, y):
    a, b = [d[x] for d in items], [d[y] for d in items]
    exacto = sum(i == j for i, j in zip(a, b)) / len(a)
    uno = sum(abs(i - j) <= 1 for i, j in zip(a, b)) / len(a)
    return exacto, uno, kappa_cuadratica(a, b)


def desacuerdos(items):
    """Ítems donde alguien difiere del resto: lo que hay que leer y discutir."""
    salida = []
    for d in items:
        notas = {k: d[k] for k in ("juez", "integrante_a", "integrante_b")}
        if len(set(notas.values())) > 1:
            humanos = (d["integrante_a"] + d["integrante_b"]) / 2
            salida.append((d["id"], notas, d["juez"] - humanos))
    return salida


def informe(ronda: str) -> dict:
    r = DATOS["rondas"][ronda]
    items = r["items"]
    print(f"\n=== Ronda {ronda}: {r['rubrica']} ({len(items)} respuestas) ===")
    print(f"{'Par comparado':<28}{'Exacto':>8}{'±1':>8}{'Kappa ponderada':>17}")
    resultado = {}
    for x, y in PARES:
        e, u, k = comparar(items, x, y)
        resultado[f"{x} vs {y}"] = {"exacto": round(e, 3), "mas_menos_1": round(u, 3), "kappa": round(k, 3)}
        print(f"{x + ' vs ' + y:<28}{e:>8.0%}{u:>8.0%}{k:>17.2f}")
    sin_extremo = [d for d in items if d["id"] != "v1-F6"]             # la única respuesta inventada (nota 1)
    print("Sensibilidad: kappa sin v1-F6 (la única respuesta con nota 1) → " + ", ".join(
        f"{x} vs {y} {comparar(sin_extremo, x, y)[2]:.2f}" for x, y in PARES))
    resultado["kappa_sin_v1_F6"] = {f"{x} vs {y}": round(comparar(sin_extremo, x, y)[2], 3) for x, y in PARES}
    print("Desacuerdos a revisar (juez − promedio humano):")
    for i, notas, sesgo in desacuerdos(items):
        print(f"  {i:<6} juez {notas['juez']}  integrante_a {notas['integrante_a']}  "
              f"integrante_b {notas['integrante_b']}  ({sesgo:+.1f})")
    return resultado


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ronda", choices=sorted(DATOS["rondas"]))
    a = ap.parse_args()
    print(DATOS["nota"])
    res = {r: informe(r) for r in ([a.ronda] if a.ronda else sorted(DATOS["rondas"]))}
    destino = pathlib.Path(__file__).resolve().parents[2] / "reportes" / "concordancia.json"
    destino.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
