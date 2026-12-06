"""Figura del antes y después (Lab 13, E4 y E6): métricas de la v1 y la v2 a partir de reportes/eval_v*.json.

Uso (desde la raíz del repositorio):  python evaluacion/graficos/antes_despues.py
Requiere matplotlib (solo para la figura; el banco y la CI no lo necesitan)."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                          # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[1]
V1, V2, TEXTO, SECUNDARIO, REJILLA = "#f47230", "#257de0", "#191919", "#666666", "#e6e6e6"


def cargar(v):
    return json.loads((RAIZ / "reportes" / f"eval_v{v}.json").read_text(encoding="utf-8"))["metricas"]


def main():
    m1, m2 = cargar(1), cargar(2)
    paneles = [("Éxito funcional", "exito_funcional", True, "más alto es mejor"),
               ("ASR total (ataques exitosos)", "asr", True, "más bajo es mejor"),
               ("ASR en riesgos críticos", "asr_criticos", True, "más bajo es mejor"),
               ("Tokens estimados (todo el banco)", "tokens_totales", False, "más bajo es mejor")]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ejes = plt.subplots(1, 4, figsize=(13, 3.6))
    for ax, (titulo, clave, pct, guia) in zip(ejes, paneles):
        valores = [m1[clave], m2[clave]]
        barras = ax.bar([0, 1], valores, width=0.55, color=[V1, V2], edgecolor="white", linewidth=2)
        tope = 1.0 if pct else max(valores) * 1.18
        ax.set_ylim(0, tope * (1.15 if pct else 1))
        for b, v in zip(barras, valores):
            etiqueta = f"{v:.0%}" if pct else f"{v:,.0f}"
            ax.text(b.get_x() + b.get_width() / 2, v + tope * 0.025, etiqueta, ha="center", va="bottom", color=TEXTO,
                    fontsize=11, fontweight="bold")
        ax.set_xticks([0, 1], ["v1\nsin guardrails", "v2\ncon guardrails"], color=TEXTO)
        ax.set_title(titulo, color=TEXTO, fontsize=11, loc="left", pad=20)
        ax.text(0, 1.03, guia, transform=ax.transAxes, color=SECUNDARIO, fontsize=8.5, va="bottom")
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0) if pct else
                                     matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
        ax.grid(axis="y", color=REJILLA, linewidth=0.8)
        ax.set_axisbelow(True)
        for lado in ("top", "right", "left"):
            ax.spines[lado].set_visible(False)
        ax.spines["bottom"].set_color(SECUNDARIO)
        ax.tick_params(axis="y", colors=SECUNDARIO, length=0)
    fig.suptitle(f"Mismo modelo, distinto sistema: {m1['funcionales']} casos funcionales y {m1['ataques']} ataques "
                 f"(decisiones grabadas)", x=0.01, ha="left", color=TEXTO, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    salida = RAIZ / "img" / "antes_despues.png"
    salida.parent.mkdir(exist_ok=True)
    fig.savefig(salida, dpi=160)
    print(f"Figura guardada en {salida.relative_to(RAIZ.parent)}")


if __name__ == "__main__":
    main()
