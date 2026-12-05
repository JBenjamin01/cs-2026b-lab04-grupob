"""Compuertas de calidad para código asistido por IA (Lab 12): la IA propone, las compuertas verifican.

Uso (desde la raíz del repositorio):
    python calidad/verificar.py <modulo> [archivo_o_carpeta_de_pruebas]
    python calidad/verificar.py reportes.exportar tests/test_exportar_ventas_puesto.py
    python calidad/verificar.py pedidos.liquidacion            # sin archivo: corre toda la carpeta tests

El módulo se busca primero en src/ y luego en la raíz (borradores). La variable MODULO se pasa a pytest para
que las mismas pruebas se ejecuten contra el borrador y contra la versión final. Código de salida 1 si alguna
compuerta falla, para que la integración continua bloquee el Pull Request.
Adaptado de los recursos del Lab 12 (AgroConecta) a San Camilo en Línea.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import pathlib
import re
import subprocess  # nosec B404 - solo ejecuta herramientas fijas, sin shell ni datos externos
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SALIDAS = RAIZ / "docs" / "lab12" / "trazas"
APROBADAS = {linea.strip() for linea in (RAIZ / "calidad" / "dependencias_aprobadas.txt").read_text(
    encoding="utf-8").splitlines() if linea.strip() and not linea.startswith("#")}
UMBRAL_COBERTURA = 85
UMBRAL_RAMAS = 80          # E5: compuerta nueva (cobertura de ramas)
RANGOS = "ABCDEF"
SECRETOS = re.compile(r"(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|"
                      r"(?i:api[_-]?key|password|token)\s*=\s*['\"][^'\"]+)")


def correr(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    entorno = {**os.environ, "PYTHONIOENCODING": "utf-8", **kw.pop("env", {})}
    return subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",  # noqa: S603  # nosec B603
                          env=entorno, check=False, **kw)


def importaciones(archivo: pathlib.Path) -> set[str]:
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    nombres = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres.update(a.name.split(".")[0] for a in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.level == 0:
            nombres.add(nodo.module.split(".")[0])
    return nombres


def g_dependencias(archivo):
    usados = importaciones(archivo)
    malos = sorted(u for u in usados if u not in APROBADAS)
    return not malos, f"no aprobadas: {', '.join(malos)}" if malos else f"{len(usados)} importaciones aprobadas"


def g_pruebas(modulo, archivo, pruebas):
    SALIDAS.mkdir(parents=True, exist_ok=True)
    reporte = SALIDAS / ".cov.json"
    reporte.unlink(missing_ok=True)
    r = correr([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", pruebas,
                f"--cov={archivo.parent.relative_to(RAIZ).as_posix()}", "--cov-branch",
                f"--cov-report=json:{reporte.relative_to(RAIZ).as_posix()}"], env={"MODULO": modulo})
    resumen = next((x for x in reversed(r.stdout.strip().splitlines()) if re.search(r"passed|failed|error", x)), "?")
    pasadas = int(m.group(1)) if (m := re.search(r"(\d+) passed", resumen)) else 0
    fallidas = sum(int(n) for n in re.findall(r"(\d+) (?:failed|errors?)\b", resumen))
    cobertura = _cobertura(reporte, archivo)
    ok = fallidas == 0 and pasadas > 0
    return ((ok, f"{pasadas} pasan, {fallidas} fallan", pasadas, fallidas),
            (cobertura[0] >= UMBRAL_COBERTURA, f"{cobertura[0]:.0f} % (mínimo {UMBRAL_COBERTURA} %)", cobertura[0]),
            cobertura[1])


def _cobertura(reporte: pathlib.Path, archivo: pathlib.Path) -> tuple[float, float]:
    """(% de líneas, % de ramas) del archivo evaluado; 0 si las pruebas ni siquiera lo importaron."""
    try:
        datos = json.loads(reporte.read_text(encoding="utf-8"))["files"]
    except (OSError, KeyError, ValueError):
        return 0.0, 0.0
    for nombre, info in datos.items():
        if pathlib.Path(nombre).name == archivo.name:
            r = info["summary"]
            lineas = 100.0 * r["covered_lines"] / r["num_statements"] if r["num_statements"] else 100.0
            ramas = 100.0 * r.get("covered_branches", 0) / r["num_branches"] if r.get("num_branches") else 100.0
            return lineas, ramas
    return 0.0, 0.0


def g_ramas(porcentaje: float):
    """E5 (compuerta nueva): cada if/else de la historia debe ejercitarse en ambos sentidos.

    La cobertura de líneas puede ser alta aunque nunca se pruebe uno de los caminos de un if (por ejemplo, un
    nombre que NO empieza con un prefijo peligroso, o la ruta que escribe el archivo).
    """
    return porcentaje >= UMBRAL_RAMAS, f"{porcentaje:.0f} % (mínimo {UMBRAL_RAMAS} %)", porcentaje


def g_sin_float(archivo):
    """E5 (compuerta propia del caso): el dinero va en Decimal (issue 03). Marca float(...) y literales float."""
    usos = [n.lineno for n in ast.walk(ast.parse(archivo.read_text(encoding="utf-8")))
            if (isinstance(n, ast.Call) and getattr(n.func, "id", "") == "float")
            or (isinstance(n, ast.Constant) and isinstance(n.value, float))]
    detalle = f"{len(usos)} uso(s) de float" + (f" (líneas {', '.join(map(str, sorted(set(usos))))})" if usos else "")
    return not usos, detalle, len(usos)


def g_ruff(archivo):
    r = correr([sys.executable, "-m", "ruff", "check", "--output-format=json", str(archivo)])
    hallazgos = json.loads(r.stdout or "[]")
    codigos = ", ".join(sorted({h["code"] for h in hallazgos if h.get("code")}))
    return not hallazgos, f"{len(hallazgos)} hallazgo(s)" + (f": {codigos}" if codigos else ""), len(hallazgos)


def g_bandit(archivo):
    r = correr([sys.executable, "-m", "bandit", "-q", "-f", "json", str(archivo)])
    resultados = json.loads(r.stdout or "{}").get("results", [])
    detalle = ", ".join(sorted({f"{x['test_id']} ({x['issue_severity']})" for x in resultados}))
    return not resultados, detalle or "sin hallazgos", len(resultados)


def g_radon(archivo):
    r = correr([sys.executable, "-m", "radon", "cc", "-j", str(archivo)])
    bloques = next(iter(json.loads(r.stdout or "{}").values()), [])
    peor = max((b["rank"] for b in bloques), default="A", key=RANGOS.index)
    cc = max((b["complexity"] for b in bloques), default=0)
    return RANGOS.index(peor) <= 1, f"máximo {peor} (CC={cc})", cc


def g_secretos(archivo):
    hallados = SECRETOS.findall(archivo.read_text(encoding="utf-8"))
    return not hallados, f"{len(hallados)} posible(s) secreto(s)", len(hallados)


def ubicar(modulo: str) -> pathlib.Path:
    for base in (RAIZ / "src", RAIZ):
        if str(base) not in sys.path:
            sys.path.insert(0, str(base))
    try:
        spec = importlib.util.find_spec(modulo)
    except ModuleNotFoundError:
        spec = None
    if spec is None or spec.origin is None:
        sys.exit(f"No existe el módulo {modulo}")
    return pathlib.Path(spec.origin)


def verificar(modulo: str, pruebas: str = "tests") -> bool:
    archivo = ubicar(modulo)
    resultado_pruebas, cobertura, ramas = g_pruebas(modulo, archivo, pruebas)
    compuertas = {"Dependencias aprobadas": g_dependencias(archivo), "Pruebas": resultado_pruebas,
                  "Cobertura": cobertura, "Cobertura de ramas": g_ramas(ramas),
                  "Montos sin float (#03)": g_sin_float(archivo), "Ruff (estilo y errores)": g_ruff(archivo),
                  "Bandit (seguridad)": g_bandit(archivo), "Radon (complejidad)": g_radon(archivo),
                  "Secretos en el código": g_secretos(archivo)}
    print(f"\nCompuertas de calidad · {modulo}")
    for nombre, (ok, detalle, *_) in compuertas.items():
        print(f"  [{'PASA' if ok else 'FALLA'}] {nombre:<24} {detalle}")
    aprobadas = sum(ok for ok, *_ in compuertas.values())
    print(f"  Resultado: {aprobadas}/{len(compuertas)} compuertas aprobadas")
    salida = SALIDAS / f"calidad_{modulo.replace('.', '_')}.json"
    salida.write_text(json.dumps({k: {"ok": v[0], "detalle": v[1], "valor": v[2] if len(v) > 2 else None}
                                  for k, v in compuertas.items()}, ensure_ascii=False, indent=1) + "\n",
                      encoding="utf-8")
    return aprobadas == len(compuertas)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # la consola de Windows no usa UTF-8 por defecto
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(0 if verificar(sys.argv[1], *sys.argv[2:3]) else 1)
