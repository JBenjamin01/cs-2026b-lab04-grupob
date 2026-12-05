---
description: Genera specs/<hu>/spec.md, plan.md y tasks.md a partir de una historia de usuario y de AGENTS.md
argument-hint: <hu> "<historia de usuario>"
---
Lee AGENTS.md completo y una historia ya terminada como modelo (specs/hu-12/). NO escribas código ni pruebas.
Crea la carpeta specs/$1/ con tres archivos para esta historia: $2

1. spec.md
   - Historia en formato Como / quiero / para.
   - «Reglas que se reutilizan»: nombra las funciones de AGENTS.md que aplican (no inventes funciones).
   - 4 o más escenarios Gherkin verificables con datos concretos y números calculados; al menos uno de
     seguridad o caso borde.
   - «Fuera de alcance» con lo que NO pide la historia.
2. plan.md: módulo y capa (respeta .importlinter), qué se reutiliza, cómo, qué NO hacer y metas de calidad.
3. tasks.md: 4 o más tareas pequeñas; T1 siempre son las pruebas en ROJO; una tarea = un commit.

Reglas: sin dependencias fuera de calidad/dependencias_aprobadas.txt; dinero en Decimal; datos ficticios.
Termina con una lista de dudas para el humano y marca con «REVISAR» cualquier número que no puedas verificar.
