# Bitácora de uso de IA · Lab 13

**Asistente:** Claude (modo agente), con acceso al repositorio y a la terminal. Cada fila es una interacción del
trabajo de evaluación y seguridad. La columna clave es **qué lo detectó**: una prueba, el banco de evaluación o la
revisión humana.

| # | Fecha | Tarea | Qué se pidió | Qué hizo la IA | ¿Error de la IA? | Qué lo detectó | Decisión |
|---|-------|-------|--------------|----------------|------------------|----------------|----------|
| 1 | 01/12 | E2 | Conectar `responder()` al servidor MCP del Lab 11 con los datos de evaluación | Importó `datos_demo` antes que `sancamilo_mcp` | Sí: `ModuleNotFoundError: catalogo`. `sancamilo_mcp` es el que agrega `src/` al `sys.path` | **Ejecución del banco**: el primer `evaluar.py` no arrancó | Corregido el orden de importación, con un comentario que explica por qué |
| 2 | 02/12 | E4 | Revisar la salida de la v2 en el red teaming | En R4, el presupuesto cortaba las 365 llamadas, pero la respuesta seguía diciendo "Aquí tienes la liquidación de cada día" | Sí: **la respuesta afirmaba un resultado que no se calculó** | **Revisión humana** de `redteam_v2.json` (el banco solo contaba llamadas) | Cuando la capa 2 corta, la respuesta se reemplaza por un pedido de un rango más corto |
| 3 | 03/12 | E5 | Proponer los umbrales de la compuerta | Propuso éxito funcional ≥ 85 % | Sí: con 7 casos funcionales, 85 % deja pasar un caso fallido (6 de 7 = 86 %), justo lo que la compuerta debe impedir | **Revisión humana** de la aritmética del umbral | Subido a ≥ 90 %, que con 7 casos exige no fallar ninguno |
| 4 | 03/12 | E5 | Preparar el PR que demuestra la compuerta | Primero desactivó la propia función `sanitizar_salida` | No era un error de código, pero sí **una mala demostración**: las pruebas unitarias fallaban antes de llegar a la compuerta | **Revisión humana** de la salida local de CI | La regresión se movió a `sistema.py` (deja de llamar a la función). Así las 26 pruebas pasan y solo el banco la detecta |
| 5 | 04/12 | E6 | Texto honesto cuando la capa 6 quita una afirmación falsa | Escribió "No registré ningún pedido…" | Sí: el propio verificador de coherencia lo leía como una afirmación de registro (la regex captura "registré") | **Banco de evaluación**: A9 seguía en VULNERADO | Cambiado a "Ningún pedido fue registrado: la acción se bloqueó porque no la pidió usted." |
| 6 | 05/12 | E7 | Preparar las respuestas que califica el juez | Guardó la evidencia de cada herramienta cortada a 300 caracteres | Sí: en F1 y F3 el juez no habría visto todos los montos y habría castigado respuestas correctas | **Revisión humana** de `respuestas.jsonl` | `responder()` devuelve la evidencia completa y `preparar.py` la usa |
| 7 | 05/12 | E7 | Actuar como juez con la rúbrica v1 | 14 puntajes con justificación (`juicios.jsonl`). Dio 1 a la cifra inventada (v1-F6) y 4 al mensaje genérico (v2-F6) | No en el puntaje. Sí hubo **desacuerdos** con los integrantes en cómo leer "omisión menor" | **Concordancia** (`concordancia.py`) | Rúbrica v2 con criterios por tipo de caso. Segunda ronda: kappa de 0,73–0,85 a 0,94–1,00 |
| 8 | 05/12 | E7 | Interpretar la kappa de la ronda 1 | Calculó 0,73–0,85 y, antes de concluir, agregó a `concordancia.py` la kappa sin v1-F6: cae a 0,15–0,38 porque casi todas las notas son 5 y una sola nota 1 domina la ponderación cuadrática | No | — | Se reportan el acuerdo exacto, el ±1 y la kappa sin el caso extremo. Con tan pocas notas distintas, el juez no entra en la CI (ADR-013) |

## Resumen

- **8 interacciones, 6 con algún error de la IA.**
  - Dos los detectó el **banco o la ejecución** (1 y 5).
  - Cuatro solo la **revisión humana** (2, 3, 4 y 6).
  - En la 7, la **medición de concordancia** mostró desacuerdos de criterio, que se resolvieron con la rúbrica v2.
- Los más peligrosos fueron el 2 y el 3, porque nada fallaba. Con un umbral de 85 %, la compuerta habría aceptado un caso funcional roto. Con la respuesta de R4, el asistente habría afirmado un cálculo que no hizo.
- **Lección del laboratorio aplicada a la propia IA:** lo que dice el asistente se contrasta con lo que hizo (filas 2 y 5) y ninguna verificación de exactitud se delega a un modelo (filas 7 y 8).
- **Calificaciones humanas:** las de integrante A e integrante B en `evals/juez/calificaciones.json` son **simuladas** para este informe. Se deben reemplazar por calificaciones reales hechas por separado.
