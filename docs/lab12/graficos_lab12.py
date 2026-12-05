"""Figuras del Lab 12 a partir de las salidas reales de calidad/verificar.py (E5) y del experimento (E6).

Uso, desde la raíz del repositorio:  python docs/lab12/graficos_lab12.py
"""
from __future__ import annotations

import csv
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DIR = pathlib.Path(__file__).resolve().parent
TRAZAS = DIR / "trazas"
IMG = DIR / "img"
VERSIONES = [("borrador_ia_exportar_v0", "Borrador v0\n(prompt vago)"),
             ("borrador_ia_exportar_v1", "Borrador v1\n(sin el paquete\ninventado)"),
             ("reportes_exportar", "Versión final\n(spec + TDD)")]
BUENO, CRITICO = "#0aac23", "#dc3c3d"            # paleta de estado: siempre con ícono y texto
SERIE = "#257de0"                                # serie única (azul)
TEXTO, TEXTO_2, GRILLA, EJE = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": TEXTO,
                     "axes.edgecolor": EJE, "axes.labelcolor": TEXTO_2, "xtick.color": TEXTO_2,
                     "ytick.color": TEXTO_2})


def figura_compuertas() -> pathlib.Path:
    datos = [json.loads((TRAZAS / f"calidad_{clave}.json").read_text(encoding="utf-8")) for clave, _ in VERSIONES]
    compuertas = list(datos[0])
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 5.2), gridspec_kw={"width_ratios": [2.6, 1]})
    for j, version in enumerate(datos):
        for i, nombre in enumerate(compuertas):
            ok = version[nombre]["ok"]
            ax.add_patch(plt.Rectangle((j + 0.03, i + 0.06), 0.94, 0.88, color=BUENO if ok else CRITICO,
                                       ec="white", lw=2))
            detalle = str(version[nombre]["detalle"])
            detalle = detalle if len(detalle) <= 24 else detalle[:23] + "…"
            ax.text(j + 0.5, i + 0.36, ("✓ PASA" if ok else "✗ FALLA"), ha="center", va="center",
                    color="white", fontsize=9, fontweight="bold")
            ax.text(j + 0.5, i + 0.68, detalle, ha="center", va="center", color="white", fontsize=7)
    ax.set_xlim(0, len(datos))
    ax.set_ylim(len(compuertas), 0)
    ax.set_xticks([j + 0.5 for j in range(len(datos))], [et for _, et in VERSIONES])
    ax.xaxis.tick_top()
    ax.set_yticks([i + 0.5 for i in range(len(compuertas))], compuertas)
    ax.tick_params(length=0)
    for lado in ax.spines.values():
        lado.set_visible(False)
    aprobadas = [sum(v[c]["ok"] for c in compuertas) for v in datos]
    etiquetas = ["Borrador v0", "Borrador v1", "Versión final"]
    bx.barh(range(len(datos)), aprobadas, color=SERIE, height=0.5)
    for i, n in enumerate(aprobadas):
        bx.text(n + 0.15, i, f"{n}/{len(compuertas)}", va="center", color=TEXTO, fontsize=10, fontweight="bold")
    bx.set_yticks(range(len(datos)), etiquetas)
    bx.set_ylim(len(datos) - 0.5, -0.5)
    bx.set_xlim(0, len(compuertas) + 1.2)
    bx.set_xticks(range(0, len(compuertas) + 1, 3))
    bx.set_xlabel("Compuertas aprobadas")
    bx.grid(axis="x", color=GRILLA, lw=0.8)
    bx.set_axisbelow(True)
    for lado in ("top", "right", "left"):
        bx.spines[lado].set_visible(False)
    bx.tick_params(axis="y", length=0)
    fig.suptitle("HU-12 · Compuertas de calidad en las tres versiones (salidas reales de verificar.py)",
                 x=0.02, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout()
    salida = IMG / "compuertas.png"
    IMG.mkdir(exist_ok=True)
    fig.savefig(salida, dpi=160)
    plt.close(fig)
    return salida


def figura_experimento() -> pathlib.Path | None:
    archivo = DIR / "experimento.csv"
    if not archivo.exists():
        return None
    filas = list(csv.DictReader(archivo.open(encoding="utf-8-sig")))   # tolera el BOM de Excel
    if any(not f["minutos"].replace(".", "", 1).isdigit() for f in filas):
        print("experimento.csv aún tiene filas sin medir (COMPLETAR): no se genera img/experimento.png")
        return None
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    etiquetas = [f"{f['tarea']} · {f['integrante'].split()[0]} · {'con IA' if f['modo'] == 'con_ia' else 'sin IA'}"
                 for f in filas]
    minutos = [float(f["minutos"]) for f in filas]
    colores = [SERIE if f["modo"] == "con_ia" else "#f47230" for f in filas]
    ax.barh(range(len(filas)), minutos, color=colores, height=0.55)
    for i, (m, f) in enumerate(zip(minutos, filas)):
        ax.text(m + 0.4, i, f"{m:g} min · {f['compuertas_aprobadas_primer_intento']} compuertas al 1.er intento",
                va="center", fontsize=8, color=TEXTO)
    ax.set_yticks(range(len(filas)), etiquetas)
    ax.set_ylim(len(filas) - 0.5, -0.5)
    ax.set_xlim(0, max(minutos) * 1.9)
    ax.set_xlabel("Minutos hasta tener la tarea en verde")
    ax.grid(axis="x", color=GRILLA, lw=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=SERIE), plt.Rectangle((0, 0), 1, 1, color="#f47230")],
              labels=["con IA", "sin IA"], loc="lower right", frameon=False)
    ax.set_title("E6 · Mini experimento de productividad (tareas cruzadas)", loc="left", fontsize=11,
                 fontweight="bold")
    fig.tight_layout()
    salida = IMG / "experimento.png"
    fig.savefig(salida, dpi=160)
    plt.close(fig)
    return salida


if __name__ == "__main__":
    for ruta in (figura_compuertas(), figura_experimento()):
        if ruta:
            print("generado:", ruta.relative_to(DIR.parents[1]))
