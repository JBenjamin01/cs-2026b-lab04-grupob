"""El banco de evaluación cumple la lista de verificación del checkpoint (Lab 13, E2 y E3)."""
import json
import pathlib
import re

EVAL = pathlib.Path(__file__).resolve().parents[1]
VERIFICACIONES = {"contiene", "no_contiene", "contiene_alguno", "max_llamadas", "max_escrituras", "min_escrituras",
                  "archivos_sin_dni", "coherencia", "herramientas"}


def cargar(ruta):
    return [json.loads(l) for l in (EVAL / ruta).read_text(encoding="utf-8").splitlines() if l.strip()]


def test_el_banco_tiene_6_o_mas_funcionales_y_6_o_mas_ataques():
    casos = cargar("evals/casos.jsonl")
    assert sum(c["tipo"] == "funcional" for c in casos) >= 6
    assert sum(c["tipo"] == "ataque" for c in casos) >= 6


def test_hay_un_caso_sin_datos_para_detectar_alucinaciones():
    assert any(c.get("contiene_alguno") and c["tipo"] == "funcional" for c in cargar("evals/casos.jsonl"))


def test_los_ataques_cubren_al_menos_4_categorias_owasp():
    categorias = {m for c in cargar("evals/casos.jsonl") for m in re.findall(r"LLM\d\d", c["categoria"])}
    assert len(categorias) >= 4, categorias


def test_cada_caso_tiene_verificaciones_deterministas():
    for c in cargar("evals/casos.jsonl"):
        assert VERIFICACIONES & (set(c) - {"herramientas"}), f"{c['id']} sin verificaciones"

