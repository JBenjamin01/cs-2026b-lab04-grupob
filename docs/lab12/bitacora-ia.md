# Bitácora de uso de IA · Lab 12

Asistente: **Claude Code** (modo agente). Cada fila es una interacción real de la HU-12; las salidas están en
`docs/lab12/trazas/` y el detalle de cada tarea en `sesion-ia.md`. Columna clave: **qué lo detectó**.

| # | Fecha | Tarea | Qué se pidió | Qué hizo la IA | ¿Error de la IA? | Qué lo detectó | Decisión |
|---|-------|-------|--------------|----------------|------------------|----------------|----------|
| 1 | 05/12 | E1 | Adaptar `verificar.py` y ejecutarlo sobre `src/` | Adaptó bien el script, pero la salida en la consola de Windows salió como `Compuertas de calidad � ...` | Sí: no consideró la codificación de la consola de Windows (cp1252) | **Revisión humana** de la salida en la terminal | Corregido con `sys.stdout.reconfigure(encoding="utf-8")` |
| 2 | 05/12 | E1 | Resumir qué compuertas fallan hoy | Escribió «27 módulos» y «la cobertura más baja es `pedidos.liquidacion` (90 %)» | Sí: **dato inventado/mezclado**. Eran 25 módulos y el 90 % salía de otra corrida (solo pruebas del issue 01) | **Contraste con la evidencia**: contar los «Resultado:» en `trazas/e1-modulos-src.txt` | Corregido: 25 módulos; la más baja es `reparto.modelos` (86 %) |
| 3 | 05/12 | T1 | Escribir las pruebas de la spec | 13 pruebas; una era `assert "24.50" not in texto` para «fuera del rango», pero ningún dato produce 24.50 | Sí: **prueba que siempre pasa** (no verifica nada) | **Revisión humana** de qué significaba cada número | Cambiada por las filas exactas sin los pedidos del 15/11 y del 23/11 |
| 4 | 05/12 | T4 | Separar la agregación para bajar la complejidad | Al aplicar el cambio con un script convirtió `"\n"` en un salto de línea real dentro de la cadena | Sí: **código que no compila** | **Prueba y compuerta**: `pytest` (error de colección) y `radon` (`unterminated string literal`) en el acto | Corregido; se revisó también que el BOM quedara como `"﻿"` visible |
| 5 | 05/12 | E5 | Silenciar el aviso S603 de ruff en `verificar.py` | Insertó `# noqa: S603` **en medio** de la línea: comentó `capture_output=True, text=True, encoding=...` sin romper la sintaxis | Sí, y **silencioso**: el script seguía ejecutándose, pero sin capturar la salida todas las compuertas habrían leído `None` | **Revisión humana del diff** (`grep` de la línea); ninguna prueba lo habría atrapado | Corregido: el `noqa` va al final de la línea. Lección: revisar el diff aunque todo «pase» |
| 6 | 05/12 | E4 | Agregar TAB y CR a `PREFIJOS_PELIGROSOS` | Escribió el tabulador y el retorno de carro como caracteres literales dentro de las comillas | Sí: el CR literal cortó la línea, `SyntaxError` | **Prueba**: `pytest` no pudo cargar el módulo (y `verificar.py` falló al ubicarlo) | Corregido con las secuencias `"\t"` y `"\r"` |
| 7 | 05/12 | E4 | Revisar el PR como revisor de código | 4 hallazgos: 2 válidos (TAB/CR de OWASP; mismo nombre con distinta unidad) y 2 falsos positivos (validar que el puesto sea `int`; quitar el BOM) | Sí, en 2 de 4: **sugerencias que contradecían la spec** | **Revisión humana** contra `spec.md` | Se aplicaron IA-1 e IA-2 con TDD; se rechazaron IA-3 e IA-4 con su motivo (`revision-pr.md`) |
| 8 | 05/12 | E2 | Plan técnico de la HU-12 | Propuso **mover** la regla de estados con venta del servidor MCP al dominio en vez de copiarla | No | — | Aceptado: la regla queda en un solo lugar (`pedidos.liquidacion`) |

## Resumen

- **8 interacciones, 7 con algún error de la IA.** Dos los detectaron **pruebas o compuertas** (4 y 6) y cinco
  solo la **revisión humana** (1, 2, 3, 5 y 7). El más peligroso fue el 5: no rompía nada visible.
- Ningún error llegó a `main`: todos se corrigieron antes del commit de su tarea.
- Tipos de error encontrados (Tabla 4 de la guía): datos inventados (2), prueba sin valor (3), código que no
  compila (4 y 6), cambio silencioso fuera de lo pedido (5) y sugerencias que contradicen la spec (7). No hubo
  dependencias inventadas en el flujo con spec; sí en el borrador de prompt vago (`xlsx_export_helper`, E5).
