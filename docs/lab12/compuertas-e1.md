# E1 — Compuertas de calidad sobre el código actual (antes de la HU-12)

Fecha: 05/12/2026 · Rama `feat/lab12-e1-e3` · Python 3.10 en Windows y 3.12 en GitHub Actions.

## Qué se adaptó de los recursos (AgroConecta → San Camilo en Línea)

| Archivo | Cambio respecto al recurso del docente |
|---------|-----------------------------------------|
| `AGENTS.md` | Contexto real del proyecto: módulos de `src/`, capas de `.importlinter` (Lab 08), reglas de negocio que ya existen (issues 01, 02 y 03, estados de venta, reglas por mercado como datos) y prohibiciones propias (`float` para dinero, tocar `src/pedidos/antes/`) |
| `CLAUDE.md` | Nuevo: remite a `AGENTS.md` y agrega lo propio de Claude Code (comando `/implementar-tarea`) |
| `pyproject.toml` | Ruff con E, F, B, S y C90; excluye `src/pedidos/antes` (versión del Lab 07 que se conserva para comparar) |
| `calidad/dependencias_aprobadas.txt` | Biblioteca estándar que usa el proyecto y los módulos de `src/`; `subprocess`, `os` y `pickle` quedan fuera a propósito |
| `calidad/verificar.py` | Busca el módulo en `src/` y en la raíz; el archivo de pruebas es un argumento (antes estaba fijo); llama a las herramientas con `python -m` (funciona en Windows sin tocar el PATH); detecta también tokens `ghp_`; guarda las salidas en `docs/lab12/trazas/` |
| `.github/workflows/calidad.yml` | Se agregó el trabajo `compuertas-ia` al flujo de calidad que ya existía (Lab 07) en lugar de crear otro archivo con el mismo nombre |

## Resultado sobre los 25 módulos de `src/` (sin `__init__` ni `antes/`)

```
python calidad/verificar.py <modulo>      # pruebas: toda la carpeta tests; salida completa en trazas/e1-modulos-src.txt
```

| Compuerta | Módulos que fallan | Detalle |
|-----------|--------------------|---------|
| Dependencias aprobadas | 4 de 25 | `pagos.pasarelas` y `pagos.resiliencia` usan `time`; `mercados.reglas` usa `types`; `catalogo.generador_nombres` usa `jsonschema` |
| Pruebas | 0 | 128 pasan, 1 skipped, 1 xfailed |
| Cobertura ≥ 85 % | 0 | Las más bajas, justo encima del umbral: `reparto.modelos` 86 %, `notificaciones.puertos` y `pagos.resiliencia` 87 % |
| Ruff | 0 | `src/` queda en 0 hallazgos con las reglas de `pyproject.toml` |
| Bandit | 0 | Sin hallazgos en `src/` |
| Radon (máx. B) | 0 | El peor bloque fuera de `antes/` es B (CC = 8, `pedidos.servicio` y `mercados.reglas`) |
| Secretos | 0 | — |

Fuera de `src/` (no entra en las compuertas de la historia, pero se registra):

- Ruff: **121** hallazgos en `agentes/`, 7 en `fitness/` y 1 en `tests/` (sobre todo E741 nombres ambiguos,
  E401 varias importaciones en una línea, E701 y S311 `random` en los datos de demostración).
- Radon: `src/pedidos/antes/servicio.py` tiene `confirmar_y_pagar` en **D (29)**: es la versión «antes» del
  Lab 07 y se excluye a propósito del CI.

## Decisiones

1. `time` y `types` son biblioteca estándar y su uso está justificado (reintentos con espera y
   `MappingProxyType` para reglas inmutables): se **aprueban** en la lista en el E5, cuando se revisa la lista
   completa. `jsonschema` es una dependencia externa real (Lab 09, validación del JSON del LLM): queda
   **pendiente** de aprobar hasta fijar su versión.
2. Los hallazgos de ruff en `agentes/` no se corrigen en este laboratorio (no es código de producción del
   dominio); el CI solo exige ruff sobre `src/`.
3. El CI ejecuta por ahora las compuertas sobre `pedidos.liquidacion` (que pasa 7/7); en la tarea T4 pasa a
   ejecutarlas sobre el módulo de la historia (`reportes.exportar`).
