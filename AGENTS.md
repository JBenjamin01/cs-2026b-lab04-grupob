# AGENTS.md — San Camilo en Línea (reglas para asistentes y agentes de código)

Lab 12. Lo leen GitHub Copilot (modo agente), Claude Code (a través de `CLAUDE.md`), Gemini CLI y Codex.
Si una regla de aquí choca con lo que pide un prompt, gana este archivo y se avisa al humano.

## Contexto
- Monolito modular en Python (ADR-001), con puertos sin ciclos (ADR-004). El código vive en `src/`:
  `catalogo`, `pedidos`, `pagos`, `notificaciones`, `mercados`, `reparto`, `comun` y, desde el Lab 12,
  `reportes`. Capas (de arriba abajo, `.importlinter`): `reparto | reportes` → `pedidos` →
  `catalogo | pagos | notificaciones | mercados` → `comun`. Un módulo solo importa de capas inferiores y por su
  interfaz pública (`from pedidos import Pedido`, no `from pedidos.pedido import ...`, salvo `pedidos.liquidacion`).
- `agentes/` (Labs 10 y 11) y `prompts/` (Lab 09) no son parte del dominio: no muevas código de ahí a `src/`
  sin que la tarea lo pida.
- Cada historia tiene `specs/<hu>/spec.md`, `plan.md` y `tasks.md`: léelos antes de escribir código.
- Todos los datos son **ficticios** (puestos, clientes, celulares 900000000).

## Reglas de negocio que ya existen (reutilízalas, no las reescribas)
- Dinero siempre en `Decimal` y redondeo `ROUND_HALF_UP` al céntimo: `pedidos.pedido.a_soles` (issue 03).
- Comisión por puesto y por pedido: `pedidos.liquidacion.comision_del_pedido` y `abonos_a_puestos` (issues 01 y 03).
- Qué cuenta como venta: pedido cobrado (PAGADO, PREPARADO, EN_CAMINO, ENTREGADO) y subpedido no RECHAZADO
  ni ANULADO. Desde la HU-12 vive en `pedidos.liquidacion` (`ESTADOS_CON_VENTA`, `subpedidos_vendidos`).
- Vitrina sin agotados: `catalogo.vitrina.productos_visibles` (issue 02).
- Las reglas de cada mercado (comisión, mínimos, horario) son datos: `mercados.ReglasMercado` (ADR-006).

## Forma de trabajo
1. Una tarea de `tasks.md` a la vez. Primero la prueba (debe fallar), luego el código mínimo para que pase.
2. Reutiliza funciones existentes antes de crear nuevas (lista de arriba).
3. Funciones pequeñas: complejidad ciclomática máxima B (≤ 10) por función.
4. Explica en el resumen qué cambiaste, por qué y cómo lo verificaste (salida de las compuertas).
5. Mensajes de commit en español, en imperativo y con la tarea: `T3: ...`. Si la IA escribió el código,
   agrega la línea final `Asistencia-IA: <herramienta>` (ADR-012).

## Compuertas de calidad (todas deben pasar antes del Pull Request)
```
python -m pytest -q tests
python calidad/verificar.py <modulo> [archivo_de_pruebas]
```
`verificar.py` revisa: dependencias aprobadas, pruebas, cobertura ≥ 85 %, ruff, bandit, radon (máx. B) y
secretos. Ejemplo: `python calidad/verificar.py reportes.exportar tests/test_exportar_ventas_puesto.py`.

## Prohibido
- Agregar dependencias que no estén en `calidad/dependencias_aprobadas.txt` (verifica que el paquete exista).
- Modificar o borrar pruebas existentes para que pasen; marcar pruebas como `skip` sin decirlo.
- Usar `shell=True`, `eval`, `exec`, `pickle` o `os.system`; armar rutas o SQL con datos externos.
- Usar `float` para montos.
- Incluir claves de API, tokens o datos personales reales en código, pruebas, prompts o commits.
- Tocar `src/pedidos/antes/` (se conserva solo para comparar, Lab 07).
