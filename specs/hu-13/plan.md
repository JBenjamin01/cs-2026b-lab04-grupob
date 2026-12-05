# Plan técnico · HU-13

## Dónde va
- `src/reportes/reposicion.py`, en la capa `reportes` (puede importar de `catalogo`; nadie importa de reportes).
- Función pura `lista_reposicion(productos, numero_puesto, umbrales) -> list[FilaReposicion]` y, opcional,
  `exportar_reposicion_csv(...)` que reutiliza `_celda_segura` y el formato de la HU-12 (`;`, BOM).

## Qué se reutiliza
- El criterio de la vitrina (`productos_visibles`, issue 02) para no contradecir lo que ve el cliente.
- `reportes.exportar._celda_segura` para el CSV (no se reescribe el saneamiento).

## Qué NO hacer
- No leer ni escribir stock en la base de datos; no usar `float`.
- No duplicar la lista de prefijos peligrosos.
- No incluir productos con `disponible = False`.

## Calidad
- `python calidad/verificar.py reportes.reposicion tests/test_reposicion.py` en 9/9.
- Complejidad máxima B; cobertura ≥ 85 % y de ramas ≥ 80 %.
