# Plan técnico · HU-12

## Dónde va
- Módulo nuevo **`src/reportes/`** con `exportar.py`. `reportes` es una capa superior a `pedidos`
  (`.importlinter`: `reparto | reportes` → `pedidos` → ...): puede importar de `pedidos`, nadie importa de
  `reportes`. No importa de `pagos` ni de `agentes/`.
- Función pública `exportar_ventas_puesto_csv(pedidos, numero_puesto, inicio, fin, tasa) -> str`: función
  **pura**, devuelve el texto del CSV; escribir el archivo es responsabilidad de quien la llama.

## Qué se reutiliza (no se reescribe)
- **Regla de qué cuenta como venta.** Hoy vive solo en el servidor MCP del Lab 11
  (`ESTADOS_CON_VENTA` en `agentes/mcp/servidor_mcp/sancamilo_mcp.py`). Se mueve al dominio, a
  `pedidos/liquidacion.py`, como `ESTADOS_CON_VENTA` y `subpedidos_vendidos(pedido)`, y el servidor MCP pasa
  a importarla (T4): la regla queda en **un solo lugar**.
- `comision_del_pedido` y `abonos_a_puestos` (issues 01 y 03) para la comisión y el abono **por pedido**.
- `PedidoPuesto.subtotal()` y `LineaPedido.subtotal()` (Composite del Lab 07) para los importes.

## Cómo
- Biblioteca estándar `csv` con `delimiter=";"` y `lineterminator="\n"`; BOM `﻿` al inicio. Sin
  dependencias nuevas (`AGENTS.md`).
- Saneamiento de celdas de texto con `_celda_segura(texto)`: prefijo `'` si empieza con `=`, `+`, `-` o `@`
  (OWASP, *CSV Injection*). Solo se aplica a texto que viene de usuarios (nombre del producto y unidad).
- Agregar por producto con un `dict` de nombre → (unidad, cantidad, total) en `Decimal`; ordenar por total
  descendente y nombre.
- Validar el rango al inicio: `inicio > fin` → `ValueError` con «inicio» en el mensaje.

## Qué NO hacer
- No usar `float`, `subprocess`, `os.system` ni escribir archivos.
- No calcular la comisión sobre el total de la semana (rompe el issue 01).
- No copiar la tupla de estados dentro de `reportes` (sería la regla duplicada).
- No tocar las pruebas existentes ni las de `tests/test_exportar_ventas_puesto.py` una vez en rojo.

## Calidad
- Complejidad máxima B por función (radon) y cobertura ≥ 85 % del archivo.
- `python calidad/verificar.py reportes.exportar tests/test_exportar_ventas_puesto.py` en 7/7.
- `lint-imports` en verde con `reportes` agregado a `.importlinter`.
