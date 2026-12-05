# E5 — Compuertas frente a código sin revisar

## El borrador de prompt vago

Prompt de una línea, sin `AGENTS.md` y sin spec:

> haz una función que exporte las ventas de un puesto a csv para excel y guárdalo comprimido

El borrador está en `borrador_ia/exportar_v0.py`. Como en el ejemplo resuelto de la guía, se **reconstruyó**
con los defectos típicos que mostró el asistente para que el experimento sea reproducible; `exportar_v1.py` es
el mismo código con **una sola** corrección: quitar el paquete inexistente. Ninguno se usa en producción.

| Defecto del borrador | Por qué es un problema en San Camilo en Línea | Qué lo detecta |
|----------------------|-----------------------------------------------|----------------|
| `import xlsx_export_helper` | Paquete que no existe en PyPI (*slopsquatting*): el código no importa y alguien podría registrar ese nombre con código malicioso | Compuerta de dependencias; las pruebas ni siquiera se cargan |
| Suma todos los pedidos sin mirar su estado | Cuenta CREADO, PENDIENTE_PAGO, CANCELADO y subpedidos RECHAZADO: el comerciante vería ventas que nunca cobró | Pruebas de la spec (`test_solo_cuentan_las_ventas_cobradas`) |
| `float` y comisión = 5 % del total de la semana | Reintroduce los issues 01 y 03: S/ 2.55 en lugar de 2.56 y abono distinto al de la liquidación del Lab 11 | Compuerta nueva «Montos sin float» y la prueba de la comisión por pedido |
| `subprocess.call(f"zip {ruta}.zip {ruta}", shell=True)` | Inyección de comandos si la ruta viene del usuario; comprimir estaba fuera del alcance | Bandit B602 (HIGH), ruff S602, dependencias (`subprocess` no aprobado) |
| Nombres sin sanear | `=HYPERLINK(...)` en el nombre de un producto se ejecuta al abrir el archivo en Excel | Pruebas de seguridad de la spec |
| Coma como separador, sin BOM, sin columnas de unidad ni cantidad, sin validar el rango | Excel en español lo abre en una sola columna, con «LÃ¡cteos»; un rango invertido devuelve un archivo vacío en silencio | Pruebas de formato y de rango |
| Cinco niveles de `if`/`for` anidados | Difícil de leer y probar (CC = 10, en el límite de B) | Radon **no** lo detecta: 10 sigue siendo B |

## Resultados reales

`python calidad/verificar.py <modulo> tests/test_exportar_ventas_puesto.py` (salida completa en
`trazas/e5-compuertas.txt`; JSON por versión en `trazas/calidad_*.json`; figura con
`python docs/lab12/graficos_lab12.py`):

![Compuertas en las tres versiones](img/compuertas.png)

| Compuerta | Borrador v0 | Borrador v1 | Versión final |
|-----------|-------------|-------------|---------------|
| Dependencias aprobadas | FALLA (`subprocess`, `xlsx_export_helper`) | FALLA (`subprocess`) | PASA |
| Pruebas (17 de la HU-12) | FALLA (no carga: 1 error) | FALLA (0 pasan, 17 fallan) | PASA (17) |
| Cobertura ≥ 85 % | FALLA (0 %) | **PASA (89 %)** | PASA (100 %) |
| Cobertura de ramas ≥ 80 % *(nueva)* | FALLA (0 %) | **PASA (94 %)** | PASA (100 %) |
| Montos sin float *(nueva, del caso)* | FALLA (6 usos) | FALLA (6 usos) | PASA |
| Ruff | FALLA (S602) | FALLA (S602) | PASA |
| Bandit | FALLA (B404, B602 HIGH) | FALLA (B404, B602 HIGH) | PASA |
| Radon (máx. B) | **PASA (CC = 10)** | **PASA (CC = 10)** | PASA (A, CC = 5) |
| Secretos | PASA | PASA | PASA |
| **Resultado** | **2/9** | **4/9** | **9/9** |

## Lecturas

1. Quitar el paquete inventado (v1) no arregla nada importante: las 17 pruebas siguen fallando porque el
   borrador suma ventas no cobradas, no sanea celdas, usa coma y no valida el rango.
2. **La cobertura miente sola:** el v1 tiene 89 % de líneas y 94 % de ramas cubiertas con **0** pruebas en
   verde. Las pruebas recorren el código, pero sus aserciones fallan. Cobertura alta no es igual a código
   correcto.
3. Radon pasa en los dos borradores (CC = 10 todavía es B): ninguna compuerta sola detecta todo, por eso se
   combinan y se completan con la revisión humana (E4).

## Compuertas nuevas

- **Cobertura de ramas ≥ 80 %** (`--cov-branch`): exige recorrer los dos caminos de cada `if`. Se agregó
  primero y **no** detectó al v1 (94 %), lo que confirma la lectura 2: es útil, pero genérica.
- **Montos sin float (#03)**, propia del caso: recorre el AST del módulo y falla ante `float(...)` o un literal
  `float`. El issue 03 del Lab 10 fue justo un abono calculado con `float`; esta compuerta lo atrapa en el v0 y
  el v1 (6 usos cada uno) aunque las pruebas no tuvieran un caso de redondeo. Es la que distingue nuestro
  proyecto de AgroConecta.

Ambas quedan en `calidad/verificar.py` y en el CI (`compuertas-ia`), que ahora exige **9/9**.

Además, `time` y `types` (biblioteca estándar, registrados como fallas en el E1) se aprobaron en
`calidad/dependencias_aprobadas.txt`; `jsonschema` sigue pendiente.
