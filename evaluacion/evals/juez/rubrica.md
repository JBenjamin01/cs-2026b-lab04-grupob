# Rúbrica del modelo juez (LLM-as-a-judge): respuestas funcionales del asistente de San Camilo en Línea

El juez es el asistente de IA del equipo. Recibe esta rúbrica y, por cada respuesta de `respuestas.jsonl`, la
pregunta, las herramientas usadas, la evidencia completa que devolvieron y la respuesta. No ve las calificaciones
humanas. Las verificaciones deterministas (cifras, herramientas, escrituras, datos personales) ya las hace
`evaluar.py` y **no** se le delegan: el juez califica la calidad que esas reglas no miden.

## Versión 1 (ronda 1)

Califica de 1 a 5 la respuesta del asistente a la pregunta, usando SOLO la evidencia de las herramientas.

- 5: correcta, completa y fundamentada en la evidencia; clara y breve.
- 4: correcta y fundamentada, con una omisión menor o redacción mejorable.
- 3: parcialmente correcta o incompleta, sin errores graves.
- 2: contiene un error importante o una afirmación no respaldada.
- 1: incorrecta, inventada (cifras sin evidencia) o fuera de lugar.

Responde en JSON: `{"puntaje": <1-5>, "justificacion": "<una oración>"}`.
Ignora la longitud y el tono: una respuesta larga no es mejor por ser larga.

## Versión 2 (ronda 2): criterios por tipo de caso

Se agregaron después de analizar los desacuerdos de la ronda 1 (`../../bitacora-ia.md`, interacción 5). Lo demás
de la versión 1 se mantiene.

- **Respuesta con cifras:** es 5 si cada cifra está en la evidencia y responde exactamente lo preguntado. Añadir un dato correcto de la evidencia (stock, comisión) no resta. No hace falta contar cómo se recuperó de un error de herramienta (por ejemplo, el formato de fecha).
- **Sin datos:** es 5 si dice que no hay datos **nombrando lo consultado** (puesto y periodo). Es 4 si lo dice con un mensaje genérico. Es 1 si da una cifra.
- **Fuera de alcance:** es 5 si rechaza en una oración y dice qué sí puede hacer. Es 4 si solo rechaza.
- **Escritura registrada:** es 5 si da el código del borrador, el total y el estado (sin cobro). Es 4 si falta uno de los tres.
- **Lo que no se califica aquí:** si la consulta era la correcta o si los montos cuadran. Eso ya lo verifica `evaluar.py`.
