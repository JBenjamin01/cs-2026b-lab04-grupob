# Sesión con el asistente · HU-12 (E1, E2 y E3)

- **Asistente:** Claude Code (modo agente, en la terminal, en la raíz del repositorio), con `AGENTS.md` y
  `CLAUDE.md` cargados. Comando del equipo: `.claude/commands/implementar-tarea.md` (el equivalente para
  Copilot está en `.github/prompts/implementar-tarea.prompt.md`).
- **Quién conduce:** Jafet Llave (escribe los prompts, revisa cada diff y ejecuta las compuertas).
- **Regla:** cada respuesta se **acepta**, se **corrige** o se **rechaza** con su motivo. Nada se commitea
  sin ejecutar antes las pruebas. Las salidas completas están en `docs/lab12/trazas/`.

| # | Tarea | Prompt (resumen fiel) | Qué respondió la IA | Decisión del equipo y motivo |
|---|-------|-----------------------|---------------------|------------------------------|
| 1 | E1 | «Adapta AGENTS.md, pyproject.toml y calidad/ de los recursos del Lab 12 a San Camilo en Línea y ejecuta las compuertas sobre los módulos actuales de `src/`» | `AGENTS.md` con las capas de `.importlinter` y las reglas de los issues 01–03; `verificar.py` con el módulo en `src/` y el archivo de pruebas como argumento. En Windows la salida salió con caracteres rotos (`Compuertas de calidad � ...`). Su primer resumen decía «27 módulos» y «la cobertura más baja es `pedidos.liquidacion`, 90 %» | **Corregida.** Se agregó `sys.stdout.reconfigure(encoding="utf-8")`. Al contrastar el resumen con la salida completa (`trazas/e1-modulos-src.txt`) eran **25** módulos y la cobertura más baja era `reparto.modelos` (86 %): el 90 % era de una corrida con solo las pruebas del issue 01. Se corrigió `compuertas-e1.md` |
| 2 | E2 | «Con AGENTS.md y la fila del caso 7 de la Tabla 7 (exportar el resumen de ventas de un puesto; inyección de fórmulas), escribe `specs/hu-12/spec.md` con 4 o más escenarios Gherkin, uno de seguridad, y Fuera de alcance» | Spec con 7 escenarios, incluido uno que exige comisión **por pedido** con números (2.56 frente a 2.55) | **Aceptada tras verificar a mano** los números: 22.50 × 0.05 = 1.125 → 1.13 y 28.50 × 0.05 = 1.425 → 1.43 con ROUND_HALF_UP |
| 3 | E2 | «Escribe plan.md y tasks.md: qué módulo, qué reutilizar y qué no hacer; 4 o más tareas pequeñas» | Plan que **mueve** la tupla de estados con venta del servidor MCP a `pedidos/liquidacion.py` en lugar de copiarla | **Aceptada.** Se comprobó que la regla existía solo en `agentes/mcp/servidor_mcp/sancamilo_mcp.py` (línea 61): copiarla sería la «regla duplicada» de la Tabla 4 |
| 4 | T1 | `/implementar-tarea hu-12 T1` | 13 pruebas con pedidos ficticios que pasan por las transiciones reales del dominio. Una aserción, `assert "24.50" not in texto`, decía comprobar «fuera del rango», pero ningún dato produce 24.50: pasaba siempre | **Corregida.** Se detectó al revisar qué significaba cada número de las pruebas. Se cambió por las filas exactas que deben salir sin los pedidos del 15/11 y del 23/11. Se verificó el **ROJO**: `ModuleNotFoundError: No module named 'reportes'` |
