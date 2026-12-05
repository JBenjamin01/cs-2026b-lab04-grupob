# ADR-012: Política de uso de IA en el desarrollo

- Estado: Aceptado
- Fecha: 2026-12-05
- Decisores: Jafet Martin Llave Aguilar, Jhonatan Benjamin Mamani Céspedes
- Relacionado con: ADR-001 (monolito modular), ADR-004 (puertos sin ciclos), ADR-010 (sistema agéntico),
  ADR-011 (servidor MCP), Lab 12 (HU-12)

## Contexto

Desde el Lab 04 usamos asistentes (Gemini, ChatGPT, Claude, Copilot) para redactar, diagramar y programar, pero
sin reglas escritas: cada uno decidía qué aceptar. En el Lab 12 construimos la HU-12 (exportar el resumen de
ventas de un puesto) con Claude Code en modo agente y medimos lo que pasó:

- Con spec y TDD la versión final pasó **9/9** compuertas; el borrador de un prompt vago pasó **2/9**: importaba
  un paquete inexistente, sumaba ventas no cobradas, usaba `float` para dinero y `shell=True` (E5).
- En la bitácora (E7), **7 de 8** interacciones tuvieron algún error de la IA. Las pruebas y las compuertas
  atraparon 2; la **revisión humana**, 5, entre ellas uno silencioso (un `noqa` que comentó argumentos de una
  llamada sin romper la sintaxis).
- La revisión automática del PR acertó en 2 de 4 hallazgos; los otros 2 contradecían la spec (E4).
- La evidencia externa es matizada: METR (2025) midió desarrolladores con experiencia un 19 % **más lentos**
  con IA en repositorios que conocían, mientras creían ir más rápido; DORA (2025) reporta que la IA amplifica
  lo que el equipo ya tiene, para bien o para mal.

Hace falta una política para que la IA acelere sin bajar la calidad ni exponer datos.

## Alternativas consideradas

1. **Prohibir la IA en el código de producción.** Elimina el riesgo, pero desperdicia lo que sí funcionó
   (pruebas exhaustivas, revisión con listas conocidas como OWASP) y no es realista.
2. **Uso libre, a criterio de cada uno («vibe coding»).** Rápido para prototipos, pero es exactamente el
   borrador v0 del E5: 2/9 compuertas.
3. **Uso permitido con spec, TDD, compuertas obligatorias y revisión humana:** elegida.

## Decisión

**Herramientas permitidas:** Claude Code y GitHub Copilot (modo agente y revisión de código), Gemini CLI.
Todas leen `AGENTS.md` (Claude Code a través de `CLAUDE.md`). Servidores MCP: solo el propio (`sancamilo`) y
los que pasen `agentes/mcp/cliente/auditar.py` (ADR-011).

**Qué se delega en la IA:**
- Borradores de spec, plan y tareas, que el equipo revisa antes del commit.
- Pruebas a partir de los criterios Gherkin, que el equipo revisa número por número (bitácora, interacción 3).
- Código de **una** tarea de `tasks.md` a la vez, con el comando `/implementar-tarea`.
- Primera pasada de revisión de un PR y búsqueda de casos borde y de seguridad.
- Documentación, diagramas y gráficos a partir de datos reales.

**Qué NO se delega:**
- Decidir qué se construye y aceptar los criterios de aceptación.
- Cambiar reglas de dinero (comisión, abonos, redondeo, estados de venta) sin una prueba escrita antes por una
  persona.
- Aprobar y fusionar un PR, aprobar dependencias nuevas, tocar secretos o configuraciones de despliegue.
- Modificar pruebas existentes para que pasen.

**Compuertas obligatorias** (CI, trabajo `compuertas-ia` de `.github/workflows/calidad.yml`):
`python -m pytest -q tests`, `ruff check src` y `python calidad/verificar.py <modulo> <pruebas>` con las 9
compuertas en verde: dependencias aprobadas, pruebas, cobertura ≥ 85 %, cobertura de ramas ≥ 80 %, montos sin
`float`, ruff, bandit, radon (máx. B) y secretos. Además siguen las fitness functions del Lab 08
(`lint-imports`).

**Cómo se indica la asistencia:**
- En cada commit hecho con IA, la última línea es `Asistencia-IA: <herramienta y modo>`, por ejemplo
  `Asistencia-IA: Claude Code (modo agente)`.
- En el PR, la sección «Uso de IA» dice qué partes generó la IA y qué cambió el equipo; la revisión se registra
  con `calidad/revision_pr.md`.
- Cada historia guarda su sesión (`sesion-ia.md`) y los errores de la IA en la bitácora.

**Datos, secretos y licencias:**
- Solo datos ficticios en prompts, pruebas y fixtures (celulares `900000000`, clientes inventados). Nunca datos
  reales de comerciantes ni clientes.
- Ninguna clave de API, token ni contraseña en prompts, código ni historial de Git; la compuerta de secretos lo
  revisa en cada módulo.
- No se pega en un prompt código de terceros con licencia incompatible; si la IA reproduce un fragmento
  reconocible de otro proyecto, se descarta.
- Todo paquete que sugiera la IA se verifica en PyPI y pasa por `calidad/dependencias_aprobadas.txt` antes de
  instalarse (*slopsquatting*).

**Regla de oro:** lo que el equipo no puede explicar línea por línea no se fusiona.

## Consecuencias

**Positivas**
- El código con IA pasa por las mismas compuertas que el código manual; la HU-12 quedó en 9/9.
- La regla de venta vive en un solo lugar (`pedidos.liquidacion`): la IA la reutiliza porque `AGENTS.md` la nombra.
- Queda trazabilidad: qué hizo la IA, qué se corrigió y por qué.

**Negativas (aceptadas)**
- Más tiempo por tarea en revisar: en el experimento (E6) la tarea T-A con IA necesitó 2 iteraciones porque el
  primer intento no compilaba.
- Las compuertas no detectan todo: radon pasó en el borrador defectuoso y el error del `noqa` solo lo vio una
  persona. La revisión humana sigue siendo obligatoria.
- Mantener `AGENTS.md` y la lista de dependencias es trabajo extra en cada laboratorio.

## Responsabilidad

La responsabilidad por un defecto o una vulnerabilidad es **de quien hace el commit y de quien aprueba el PR**,
no de la herramienta. La IA es un asistente; las personas firman.
