# CLAUDE.md

Las reglas del proyecto para cualquier asistente están en [AGENTS.md](AGENTS.md): léelo completo antes de
cualquier tarea y síguelo. Este archivo solo agrega lo propio de Claude Code.

- Para implementar una tarea usa el comando del equipo: `/implementar-tarea <hu> <tarea>`
  (por ejemplo, `/implementar-tarea hu-12 T3`). Está en `.claude/commands/implementar-tarea.md`.
- No apruebes por tu cuenta comandos que escriban fuera del repositorio ni instales paquetes: pregunta.
- Al terminar, muestra la salida de `python calidad/verificar.py ...`; no digas «pasa» sin ejecutarlo.
