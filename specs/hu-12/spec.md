# HU-12 · Exportar el resumen de ventas de un puesto

> Borrador generado con Claude Code a partir de la Tabla 7 de la guía (caso 7) y de `AGENTS.md`; revisado
> por el equipo (decisiones al final del archivo).

## Historia

**Como** comerciante del Mercado San Camilo (o la administración del mercado),
**quiero** descargar en CSV el resumen de lo que vendió mi puesto entre dos fechas,
**para** abrirlo en Excel, cuadrar mis cuentas y saber cuánto me abona la plataforma.

## Reglas que se reutilizan

- Solo cuentan como venta los pedidos cobrados (PAGADO, PREPARADO, EN_CAMINO, ENTREGADO) y, dentro de ellos,
  los subpedidos que no están RECHAZADO ni ANULADO (misma regla que `liquidacion_por_puesto` del Lab 11).
- La comisión se calcula **por pedido** y se redondea al céntimo con `ROUND_HALF_UP` (issues 01 y 03), con
  `comision_del_pedido` y `abonos_a_puestos`. Por eso la comisión de la semana puede diferir en un céntimo de
  aplicar la tasa al total.
- Los montos son `Decimal`; la tasa la da `ReglasMercado.comision` del mercado (ADR-006).

## Formato del archivo

- Separador `;` (Excel en español usa la coma como separador decimal), UTF-8 con BOM (para que Excel muestre
  «Lácteos» y «Doña» bien) y fin de línea `\n`.
- Cabecera `producto;unidad;cantidad;total_soles`; una fila por producto vendido, de mayor a menor total
  (a igual total, por nombre); cantidades y montos con 2 decimales y punto.
- Al final, tres filas de resumen: `VENDIDO`, `COMISION` y `ABONO` (solo la última columna con valor).

## Criterios de aceptación (Gherkin)

```gherkin
Característica: Resumen de ventas de un puesto en CSV

  Antecedentes:
    Dado los pedidos ficticios de la semana del 2026-11-16 al 2026-11-22
    Y una comisión del mercado de 5 %

  Escenario: Exportación de un puesto con ventas
    Cuando exporto el puesto "12" del 2026-11-16 al 2026-11-22
    Entonces el CSV tiene la cabecera "producto;unidad;cantidad;total_soles"
    Y una fila por producto, de mayor a menor total, con 2 decimales
    Y las filas "VENDIDO" 51.00, "COMISION" 2.56 y "ABONO" 48.44

  Escenario: La comisión se redondea por pedido (issues 01 y 03)
    Dado que el puesto "12" vendió S/ 22.50 en un pedido y S/ 28.50 en otro
    Cuando exporto la semana
    Entonces la comisión es 1.13 + 1.43 = 2.56 y no 5 % de 51.00 = 2.55
    Y ABONO es igual a VENDIDO menos COMISION

  Escenario: Solo cuentan las ventas cobradas
    Dado pedidos CREADO, PENDIENTE_PAGO y CANCELADO del puesto "12" en la semana
    Y un pedido PAGADO en el que el puesto "12" RECHAZÓ su subpedido
    Cuando exporto la semana
    Entonces ninguno de esos pedidos se suma

  Escenario: Solo el puesto pedido y solo el rango de fechas
    Dado un pedido que incluye productos del puesto "12" y del puesto "33"
    Y pedidos del puesto "12" del 2026-11-15 y del 2026-11-23
    Cuando exporto el puesto "12" del 2026-11-16 al 2026-11-22
    Entonces no aparecen productos del puesto "33" ni ventas fuera del rango

  Escenario: Protección contra inyección de fórmulas en Excel (seguridad)
    Dado un producto cuyo nombre empieza con "=", "+", "-", "@", tabulador o retorno de carro
    Cuando exporto
    Entonces el nombre se escribe precedido de un apóstrofo (')
    Y un nombre normal como "Ají amarillo" no cambia
    Y un nombre con ";" o comillas queda entre comillas y no rompe las columnas

  Escenario: Mismo producto vendido con distinta unidad (agregado en la revisión del PR, E4)
    Dado "Palta fuerte" vendida por kg y por unidad en la semana
    Cuando exporto
    Entonces aparecen dos filas, una por unidad, y las cantidades no se suman entre sí

  Escenario: Rango de fechas inválido
    Cuando la fecha de inicio es posterior a la de fin
    Entonces se lanza ValueError con un mensaje que menciona "inicio"

  Escenario: Puesto sin ventas en el rango
    Cuando exporto el puesto "99", que no vendió nada en la semana
    Entonces el CSV tiene solo la cabecera y VENDIDO, COMISION y ABONO en 0.00
```

## Fuera de alcance

- Escribir el archivo en disco, comprimirlo o enviarlo por WhatsApp: la función devuelve el texto y lo
  guarda quien la llama (la vista de Django o un comando).
- Exportar a `.xlsx` (exigiría una dependencia nueva) o a PDF.
- Autorización (que un comerciante solo descargue su propio puesto): la resuelve la capa de presentación.
- Liquidación de todos los puestos a la vez (ya existe `liquidacion_por_puesto` en el servidor MCP).

## Decisiones revisadas por el equipo antes del commit

1. Separador `;` y punto decimal: `;` es lo que Excel en español abre directamente y el punto evita
   ambigüedad al importar (con coma decimal y coma separadora el archivo sería ilegible).
2. Comisión **por pedido** (issues 01 y 03), no 5 % del total de la semana. Se verificó a mano antes de
   aceptar el escenario: 22.50 × 0.05 = 1.125 → 1.13 y 28.50 × 0.05 = 1.425 → 1.43 (ROUND_HALF_UP), suma 2.56;
   5 % de 51.00 = 2.55.
3. Los subpedidos RECHAZADO dentro de un pedido PAGADO no cuentan (misma regla que `liquidacion_por_puesto`).
4. Lo que no pide la historia (comprimir, enviar por WhatsApp, `.xlsx`) queda en «Fuera de alcance».
5. En la revisión del Pull Request (E4) se agregaron el tabulador y el retorno de carro como prefijos
   peligrosos y el escenario de distinta unidad. Ver `docs/lab12/revision-pr.md`.
