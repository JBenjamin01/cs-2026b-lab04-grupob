# Lista de verificación para revisar código asistido por IA (Lab 12)

Se copia en la descripción o en un comentario del Pull Request y se marca punto por punto.

- [ ] El cambio implementa SOLO la tarea pedida y coincide con `spec.md` (criterios de aceptación).
- [ ] Las pruebas se escribieron antes y fallaban; ninguna prueba existente fue modificada.
- [ ] Reutiliza funciones del proyecto en lugar de duplicar reglas de negocio (`AGENTS.md`, sección «Reglas
      de negocio que ya existen»): estados de venta, comisión, abonos y redondeo.
- [ ] Montos en `Decimal` con `ROUND_HALF_UP`; ningún `float` en dinero.
- [ ] Ninguna dependencia nueva fuera de la lista aprobada (¿existe realmente el paquete?).
- [ ] Sin `shell=True`, `eval`, `exec`, `pickle`, rutas o SQL armados con datos externos, ni secretos.
- [ ] Respeta las capas de `.importlinter` (`lint-imports` en verde).
- [ ] El equipo entiende y puede explicar cada línea (si no, no se fusiona).
- [ ] Compuertas de calidad en verde en la integración continua.
- [ ] El commit indica la asistencia de IA (`Asistencia-IA: ...`) o lo dice la descripción del PR.
