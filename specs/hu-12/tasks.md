# Tareas · HU-12 (una tarea = un commit pequeño y verificable)

- [x] **T1.** Escribir las pruebas de los 7 escenarios en `tests/test_exportar_ventas_puesto.py`, con pedidos
      ficticios que recorren las transiciones reales del dominio. Deben fallar: **ROJO**.
- [x] **T2.** Crear `src/reportes/exportar.py` con `_celda_segura(texto)` hasta que pasen sus pruebas.
- [x] **T3.** Mover la regla de venta a `pedidos/liquidacion.py` (`ESTADOS_CON_VENTA`, `subpedidos_vendidos`)
      e implementar `exportar_ventas_puesto_csv` reutilizándola junto con `comision_del_pedido` y
      `abonos_a_puestos`; agregar `reportes` a `.importlinter`: **VERDE**.
- [x] **T4.** Quitar la regla duplicada del servidor MCP (importarla del dominio), ejecutar
      `python calidad/verificar.py reportes.exportar tests/test_exportar_ventas_puesto.py`, corregir hallazgos y
      apuntar el CI al módulo de la historia.
- [ ] **T5.** Pull Request: revisión de la IA y revisión humana con `calidad/revision_pr.md` (E4).
