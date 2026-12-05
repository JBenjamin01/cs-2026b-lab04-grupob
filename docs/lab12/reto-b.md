# Reto opcional B — Comando del equipo `/nueva-historia`

## Qué es

Un comando reutilizable que genera `spec.md`, `plan.md` y `tasks.md` de una historia a partir de su enunciado y
de `AGENTS.md`, con la misma forma que la HU-12. Hay dos versiones con el mismo texto:

| Asistente | Archivo | Cómo se usa |
|-----------|---------|-------------|
| Claude Code | `.claude/commands/nueva-historia.md` | `/nueva-historia hu-13 "Como comerciante quiero ver qué productos de mi puesto están agotados o por agotarse..."` |
| GitHub Copilot | `.github/prompts/nueva-historia.prompt.md` | En el chat en modo agente: `/nueva-historia` y completar `hu` e `historia` |

## Qué exige el comando (y por qué)

- Leer `AGENTS.md` y una historia terminada como modelo: el contexto evita que la IA invente funciones o capas.
- Nombrar las reglas que se reutilizan: es lo que en la HU-12 evitó duplicar la regla de venta.
- 4 o más escenarios Gherkin con números calculados, uno de seguridad o caso borde.
- T1 siempre en rojo: el flujo de TDD queda escrito en la tarea, no depende de que alguien lo recuerde.
- Marcar «REVISAR» en los números que no pueda verificar y terminar con dudas para el humano.
- **No** escribir código ni pruebas: el comando termina en la especificación, que revisa una persona.

## Demostración: HU-13 · Lista de reposición del puesto

Resultado en `specs/hu-13/` (spec con 6 escenarios, plan y 5 tareas). Revisión del equipo:

| Qué produjo el comando | Revisión |
|------------------------|----------|
| Reglas que se reutilizan: `productos_visibles` (issue 02) y `_celda_segura` (HU-12) | Correcto: existen y aplican |
| Escenario de orden con «Plátano de isla» antes que «Piña golden» | **Corregido**: la regla dice «por nombre» y «Piña» va antes que «Plátano»; se ajustó el escenario |
| Umbral por unidad de medida (2 kg y 5 unidades) con su escenario | Correcto: 3 unidades es bajo; 3 kg no |
| Dudas: umbral por producto, no publicados, orden entre agotados | Se respondieron en la spec |

La HU-13 queda lista para implementarse con `/implementar-tarea hu-13 T1` en otro ciclo; no forma parte de la
entrega del Lab 12.
