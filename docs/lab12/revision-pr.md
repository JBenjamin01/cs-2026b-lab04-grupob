# E4 — Revisión del Pull Request de la HU-12

PR: `feat/lab12-e1-e3` → `main` · Autor: Jafet Llave · Revisor humano: Jhonatan Benjamin Mamani Céspedes.
Se revisó el diff completo (E1, E2 y T1–T4) dos veces: primero con la IA y luego una persona con
`calidad/revision_pr.md`. Las correcciones se aplicaron en el commit E4 de la misma rama, con TDD: primero las
pruebas nuevas en rojo (3 fallaban) y luego el código.

## 1. Revisión automática (IA)

Herramienta: **Claude Code**, con el prompt «Revisa el diff de esta rama contra `main` como revisor de código:
correctitud, seguridad (OWASP), reglas de negocio de AGENTS.md y casos borde de `specs/hu-12/spec.md`. Da cada
hallazgo con archivo, línea, severidad y una prueba que lo demuestre».

| # | Hallazgo de la IA | Severidad | ¿Válido? | Qué se hizo |
|---|-------------------|-----------|----------|-------------|
| IA-1 | `_celda_segura` no cubre el tabulador (`\t`) ni el retorno de carro (`\r`), que OWASP también lista como prefijos de fórmula: `"\t=1+1"` se exportaba sin apóstrofo | Alta | **Sí** | Prueba nueva en rojo y luego `PREFIJOS_PELIGROSOS` con `"\t"` y `"\r"` |
| IA-2 | En `_resumir` la clave del diccionario era solo el nombre: «Palta fuerte» por kg y por unidad se sumaban en una fila (2 kg + 5 unidades = «7.00 kg») | Media | **Sí** | Prueba nueva en rojo; la clave pasó a ser `(nombre, unidad)` y la spec ganó el escenario |
| IA-3 | `numero_puesto` podría llegar como `int` (`12`) y el reporte saldría vacío en silencio; sugiere validar el tipo | Baja | **No (falso positivo)** | La firma y la spec dicen `str` y el número de puesto llega como texto desde la vista; validarlo aquí duplicaría la validación de la capa de presentación |
| IA-4 | El BOM `﻿` «puede romper» a lectores que no lo esperan; sugiere quitarlo | Baja | **No (falso positivo)** | Es un requisito de la spec: sin BOM, Excel en Windows muestra «LÃ¡cteos». Quien lo lea con Python usa `utf-8-sig` |

## 2. Revisión humana con `calidad/revision_pr.md`

| Punto de la lista | Resultado | Evidencia |
|-------------------|-----------|-----------|
| Implementa solo la historia y coincide con la spec | Sí | Los 7 escenarios de `spec.md` tienen su prueba; no hay código fuera de `reportes/` salvo mover la regla de venta (plan.md) |
| Pruebas antes y en rojo; ninguna modificada | Sí | Commit `T1` en rojo (`No module named 'reportes'`); `git diff` de `T1` a `T4` no toca las 13 pruebas; las de E4 se **agregaron** al final |
| Reutiliza en lugar de duplicar | Sí | `subpedidos_vendidos`, `comision_del_pedido` y `abonos_a_puestos`; el servidor MCP ya no tiene su copia de `ESTADOS_CON_VENTA` |
| Montos en `Decimal`, sin `float` | Sí | `grep float src/reportes` vacío |
| Sin dependencias nuevas | Sí | Compuerta «Dependencias aprobadas»: 6 importaciones aprobadas |
| Sin `shell=True`, `eval`, `exec`, secretos | Sí | Bandit sin hallazgos; compuerta de secretos en 0 |
| Respeta las capas (`lint-imports`) | Sí | `Contracts: 2 kept, 0 broken` con `reportes` en la capa superior |
| El equipo puede explicar cada línea | Sí, tras pedir una aclaración | Se pidió explicar por qué la comisión se suma pedido por pedido (issues 01 y 03) y por qué `_subpedidos_del_puesto` es un generador; se entendió y se dejó el comentario en el código |
| Compuertas en verde en el CI | Sí | Trabajo `compuertas-ia` en verde; `trazas/e4-compuertas.txt`: 7/7 con 17 pruebas |
| El commit indica la asistencia de IA | Sí | Los commits T1–T4 terminan con `Asistencia-IA: Claude Code (modo agente)` |

**Hallazgo propio de la revisión humana (H-1):** la IA revisó los prefijos peligrosos, pero no probó un nombre
con `;` o comillas, que es lo que más rompe un CSV abierto en Excel. Se agregó la prueba
`test_punto_y_coma_en_el_nombre_no_rompe_las_columnas`: **pasó sin cambiar código** (el módulo `csv` ya pone el
campo entre comillas), así que queda como prueba de regresión.

## 3. Comparación

| | IA | Persona |
|--|----|---------|
| Hallazgos válidos | 2 (IA-1 seguridad, IA-2 correctitud) | 1 (H-1, que no exigió cambio de código) |
| Falsos positivos | 2 (IA-3, IA-4: contradecían la spec) | 0 |
| Fortaleza | Rápida y exhaustiva con listas conocidas (OWASP) y casos borde de datos | Conoce el contexto (la spec, la vista, Excel en español) y descarta lo que no aplica |
| ¿Coincidieron? | En nada: se complementaron. La persona no habría pensado en TAB/CR; la IA no pensó en `;` | |

Conclusión: la revisión de la IA sirve como **primera pasada**, pero dos de sus cuatro hallazgos se habrían
aplicado mal sin una persona que conozca la spec. Después de las correcciones: **17 pruebas de la HU, 145 del
proyecto y 7/7 compuertas** (`trazas/e4-compuertas.txt`).

**Nota:** el PR 1 (#27) se fusionó por error antes de esta revisión. Por eso el commit E4 se hizo
igual en la rama `feat/lab12-e1-e3` y entra a `main` con un segundo PR desde esa misma rama, con el CI en verde.
