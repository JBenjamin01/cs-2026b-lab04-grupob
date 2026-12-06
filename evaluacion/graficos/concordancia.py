"""Figura de concordancia del juez (Lab 13, E7) a partir de reportes/concordancia.json.

Uso (desde la raíz del repositorio):  python evaluacion/graficos/concordancia.py"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                          # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[1]
R1, R2, TEXTO, SECUNDARIO, REJILLA = "#f47230", "#257de0", "#191919", "#666666", "#e6e6e6"


def main():
    datos = json.loads((RAIZ / "reportes" / "concordancia.json").read_text(encoding="utf-8"))
    pares = ["integrante_a vs integrante_b", "juez vs integrante_a", "juez vs integrante_b"]
    nombres = ["integrante A\nvs integrante B", "juez\nvs integrante A", "juez\nvs integrante B"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ejes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for ax, (titulo, clave) in zip(ejes, [("Kappa ponderada, las 14 respuestas", None),
                                          ("Kappa ponderada sin v1-F6 (la única nota 1)", "kappa_sin_v1_F6")]):
        for k, (ronda, color, etiqueta) in enumerate([("1", R1, "Ronda 1 (rúbrica v1)"), ("2", R2, "Ronda 2 (rúbrica v2)")]):
            valores = [datos[ronda][p]["kappa"] if clave is None else datos[ronda][clave][p] for p in pares]
            xs = [i + (k - 0.5) * 0.36 for i in range(3)]
            ax.bar(xs, valores, width=0.34, color=color, edgecolor="white", linewidth=2, label=etiqueta)
            for x, v in zip(xs, valores):
                ax.text(x, v + 0.02, f"{v:.2f}", ha="center", va="bottom", color=TEXTO, fontsize=9.5)
        ax.set_xticks(range(3), nombres, color=TEXTO)
        ax.set_ylim(0, 1.12)
        ax.axhline(0.6, color=SECUNDARIO, linewidth=0.9, linestyle=(0, (4, 3)))
        ax.text(2.55, 0.61, "0,60", color=SECUNDARIO, fontsize=8.5, va="bottom", ha="right")
        ax.set_title(titulo, loc="left", color=TEXTO, fontsize=11)
        ax.grid(axis="y", color=REJILLA, linewidth=0.8)
        ax.set_axisbelow(True)
        for lado in ("top", "right", "left"):
            ax.spines[lado].set_visible(False)
        ax.tick_params(axis="y", colors=SECUNDARIO, length=0)
    ejes[0].legend(frameon=False, loc="upper left", bbox_to_anchor=(0, -0.2), ncol=2)
    fig.suptitle("Concordancia del juez con los integrantes (calificaciones humanas simuladas)", x=0.01, ha="left",
                 color=TEXTO, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    salida = RAIZ / "img" / "concordancia.png"
    fig.savefig(salida, dpi=160)
    print(f"Figura guardada en {salida.relative_to(RAIZ.parent)}")


if __name__ == "__main__":
    main()
