# HU-13 · Lista de reposición del puesto (stock bajo)

> Generada con el comando del equipo `/nueva-historia hu-13 "..."` (reto opcional B del Lab 12) y revisada por
> el equipo. Todavía **no** se implementa: es la demostración del comando.

## Historia

**Como** comerciante del Mercado San Camilo,
**quiero** ver qué productos de mi puesto están agotados o por agotarse,
**para** reponerlos antes de que dejen de aparecer en la vitrina de la PWA.

## Reglas que se reutilizan

- Un producto sin stock deja de verse en la vitrina: `catalogo.vitrina.productos_visibles` (issue 02). La lista
  de reposición muestra justo lo que la vitrina oculta por stock, más lo que está cerca de ocultarse.
- Las cantidades son `Decimal` (hay ventas por kg fraccionado: 1.5 kg).
- Los nombres de producto se escriben con `reportes.exportar._celda_segura` si la lista se exporta (HU-12).

## Criterios de aceptación (Gherkin)

```gherkin
Característica: Lista de reposición de un puesto

  Antecedentes:
    Dado el puesto "12" con estos productos publicados:
      | producto        | unidad | stock |
      | Palta fuerte    | kg     | 0     |
      | Plátano de isla | kg     | 1.5   |
      | Mandarina       | kg     | 12    |
      | Piña golden     | unidad | 3     |
    Y un umbral de 2 kg para productos por kg y de 5 para productos por unidad

  Escenario: Agotados primero, luego por debajo del umbral
    Cuando pido la lista de reposición del puesto "12"
    Entonces obtengo, en este orden: "Palta fuerte" (0 kg, AGOTADO), "Piña golden" (3 unidades, BAJO)
    Y "Plátano de isla" (1.5 kg, BAJO), porque entre los BAJO se ordena por nombre
    Y "Mandarina" no aparece porque tiene 12 kg

  Escenario: El umbral depende de la unidad
    Dado "Piña golden" con 3 unidades y "Plátano de isla" con 3 kg
    Cuando pido la lista
    Entonces aparece la piña (3 < 5) y no el plátano (3 ≥ 2)

  Escenario: Productos no publicados
    Dado un producto con disponible = False y stock 0
    Cuando pido la lista
    Entonces no aparece: el comerciante lo retiró a propósito, no es una falta de stock

  Escenario: Solo el puesto pedido
    Dado productos del puesto "33" con stock 0
    Cuando pido la lista del puesto "12"
    Entonces no aparecen

  Escenario: Umbral inválido (caso borde)
    Cuando el umbral es negativo
    Entonces se lanza ValueError con un mensaje que menciona "umbral"

  Escenario: Nombre con fórmula (seguridad)
    Dado un producto llamado "=HYPERLINK(...)" con stock 0
    Cuando exporto la lista a CSV
    Entonces el nombre sale precedido de un apóstrofo, como en la HU-12
```

## Fuera de alcance

- Enviar la lista por WhatsApp o notificar automáticamente (módulo `notificaciones`, otra historia).
- Sugerir cuánto comprar o predecir la demanda.
- Cambiar el stock desde la lista.

## Dudas para el humano (salida del comando) y respuesta propuesta

1. ¿El umbral es por producto o global? → Por unidad de medida, con valores por defecto (2 kg, 5 unidades);
   por producto queda fuera de alcance.
2. ¿Se incluyen los no publicados? → No (escenario 3).
3. El comando marcó «REVISAR» en el orden entre dos productos agotados → se ordenan por nombre.
