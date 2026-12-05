---
description: Implementa UNA tarea de specs/<hu>/tasks.md con TDD y compuertas de calidad (San Camilo en Línea)
mode: agent
---
Lee AGENTS.md y los archivos specs/${input:hu}/spec.md, plan.md y tasks.md.
Implementa SOLO la tarea ${input:tarea}:
1. Si la tarea es de pruebas, escríbelas y verifica que FALLAN. Si es de código, escribe lo mínimo para que pasen.
2. Reutiliza las reglas de negocio listadas en AGENTS.md (estados de venta, comisión y abonos por pedido,
   redondeo con Decimal); no las copies.
3. Ejecuta `python -m pytest -q tests` y `python calidad/verificar.py <modulo> <archivo_de_pruebas>`.
4. No agregues dependencias fuera de calidad/dependencias_aprobadas.txt; no modifiques pruebas existentes.
5. Termina con: archivos cambiados, por qué, salida de las compuertas y dudas para el humano.
