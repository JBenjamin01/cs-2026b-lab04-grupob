# E6 — Mini experimento de productividad

## Diseño (cruzado, como `calidad/experimento.csv` de los recursos)

Dos tareas de tamaño parecido, tomadas de los hallazgos reales de la revisión del PR (E4). Cada una parte de
`src/reportes/exportar.py` **sin** su corrección (las pruebas ya existen y fallan solo las de esa tarea) y el
cambio se descarta al terminar:

| Tarea | Qué hay que lograr | Pruebas que deben pasar |
|-------|--------------------|-------------------------|
| **T-A** | Neutralizar también el tabulador y el retorno de carro en `_celda_segura` (IA-1) | `test_celda_segura_neutraliza_tabulador_y_retorno` |
| **T-B** | Que el mismo producto vendido por kg y por unidad salga en dos filas (IA-2) | `test_mismo_nombre_con_distinta_unidad_no_se_mezcla` |

Cada integrante hace una tarea **con** IA y la otra **sin** IA. Se mide desde que se lee la tarea hasta que las
17 pruebas de la HU y `python calidad/verificar.py reportes.exportar tests/test_exportar_ventas_puesto.py` están
en verde. Datos: `experimento.csv`; figura: `img/experimento.png` (`python docs/lab12/graficos_lab12.py`).

## Resultados

| Tarea | Integrante | Modo | Minutos | Iteraciones con IA | Compuertas al 1.er intento | Defectos en revisión | ¿Comprende todo? |
|-------|------------|------|---------|--------------------|----------------------------|----------------------|------------------|
| T-A | Jafet | con IA (Claude Code) | 6 | 2 | 0/7 (SyntaxError) | 0 | sí |
| T-A | Jhonatan | sin IA | 6.8 | 0 | 8/9 | 1 | sí |
| T-B | Jafet | sin IA | 16.2 | 0 | 7/9 | 2 | sí |
| T-B | Jhonatan | con IA (Claude) | 9.4 | 2 | 8/9 | 1 | sí |

La fila de T-A con IA salió de la sesión del E4 (los minutos son aproximados, desde la prueba en rojo hasta
el 7/7, cuando `verificar.py` tenía 7 compuertas): en el primer intento el asistente escribió el tabulador como
un carácter literal dentro de la cadena y el archivo no compiló (0/7: ni siquiera cargan las pruebas); en el
segundo pasó 7/7. Ver la bitácora, interacción 6. Las otras tres filas se midieron con el kit de medición
(`empezar.ps1` / `revisar.ps1`), ya con las 9 compuertas.

![Experimento E6](img/experimento.png)

## Análisis

Con IA cada tarea terminó antes: en T-A la diferencia fue mínima (6 frente a 6.8 min, 0.8 min menos, y la
fila con IA es aproximada), y en T-B fue clara (9.4 frente a 16.2 min, 6.8 min o un 42 % menos). En total,
15.4 min con IA frente a 23 min sin IA. Pero la IA no acertó a la primera: ningún intento, con o sin IA, pasó
todas las compuertas en el primer `verificar.py` (0/7 y 8/9 con IA; 8/9 y 7/9 sin IA), y en ambas tareas con
IA hicieron falta 2 iteraciones. Parte del tiempo con IA se fue en revisar y corregir lo que propuso.

**METR (Becker et al., 2025)** midió lo contrario: desarrolladores con experiencia tardaron 19 % **más** con IA.
No es una contradicción: METR usó tareas reales de unas 2 horas en repositorios grandes que conocían bien; aquí
las tareas eran de 1 a 10 líneas, con la especificación, las pruebas en rojo y las compuertas ya escritas, que
es justo el contexto donde un asistente rinde más. No registramos cuánto creíamos ahorrar antes de medir, así
que no podemos contrastar la brecha entre percepción y realidad que reporta METR.

**DORA 2025** dice que la IA amplifica lo que el equipo ya tiene. Lo vimos: las pruebas y las compuertas
atraparon los errores del primer intento (el archivo que no compiló, las compuertas que fallaron) antes de
llegar a un commit, y los 4 cambios terminaron revisados y entendidos.

**Limitaciones:** 2 personas y 4 mediciones (no es estadística); cada comparación enfrenta a personas
distintas, así que la diferencia mezcla el efecto de la IA con el de quién programa; T-A y T-B no son
idénticas; efecto de aprendizaje (quien hizo primero una tarea ya conocía el código para la otra); la fila de
T-A con IA es aproximada, se midió con 7 compuertas y con una IA que ya había visto el código en la sesión.
