# Catálogo MCP de San Camilo en Línea (Lab 11, E1)

Caso 7 — San Camilo en Línea. El servidor `sancamilo` expone el proyecto **una sola vez** para que lo usen el
asistente del IDE del equipo (VS Code + Copilot o Claude Code), la gerencia de los mercados y el agente del
Laboratorio 10, sin reescribir las herramientas para cada uno (N + M en lugar de N × M).

Partimos de la Tabla 14 de la guía (caso 7: `buscar_producto`, `pedidos_por_puesto`, ★
`registrar_pedido_borrador`; recurso «catálogo de puestos»; prompt «oferta del día») y la adaptamos al código
real del repositorio: cada herramienta llama a una función de dominio que ya existe y tiene pruebas.

## 1. Qué se expone y con qué primitiva

| Capacidad | Primitiva | ¿Escribe? | Código de dominio que usa | Justificación |
|-----------|-----------|-----------|---------------------------|---------------|
| Buscar un producto en la vitrina | Herramienta `buscar_producto` | No | `catalogo.vitrina.buscar_productos` | Consulta con parámetros que elige el modelo (texto, mercado y, opcional, puesto); respeta la regla del issue 02 (los agotados no aparecen). Máximo 20 resultados |
| Subpedidos que debe preparar un puesto | Herramienta `pedidos_por_puesto` | No | `pedidos.PedidoPuesto` (patrón State) | Consulta filtrada por puesto y estado; máximo 20 resultados para no saturar el contexto |
| Liquidación por puesto en un rango de fechas | Herramienta `liquidacion_por_puesto` | No | `pedidos.liquidacion` + `mercados.ReglasMercado` | Cálculo con parámetros; reutiliza las funciones corregidas en los issues 01 y 03 del Lab 10. Salida estructurada |
| Estado de las pruebas | Herramienta `ejecutar_pruebas` | No | `pytest tests` | Verificación rápida para el equipo; no modifica archivos |
| Registrar un pedido borrador | Herramienta ★ `registrar_pedido_borrador` | **Sí, solo crea** | `pedidos.Pedido` (estado CREADO) + `pedidos.tarifas` | Única escritura: crea un archivo nuevo `BORRADOR-NN.json`; nunca edita ni borra |
| Catálogo de puestos | Recurso `sancamilo://puestos` | No | datos del caso | Contexto estable; lo decide el host, no el modelo. Sin celulares de los comerciantes |
| Reglas de un mercado | Recurso plantilla `sancamilo://mercados/{codigo}` | No | `mercados.RepositorioMercados` (ADR-006) | Zonas de delivery, comisión y horario: datos estables que el modelo lee, no calcula |
| Estados del pedido | Recurso `sancamilo://pedidos/estados` | No | máquinas de estados del Lab 05 | Explica qué estados cuentan como venta |
| Decisiones de arquitectura | Recurso plantilla `sancamilo://adr/{numero}` | No | `docs/architecture/adr/` | Contexto estable por URI; acepta `001`, rechaza `../../secretos` |
| Oferta del día de un puesto | Prompt `oferta_del_dia(puesto)` | No | — | Lo invoca el usuario (comando con barra); sugerido para el caso 7 |
| Criterios de aceptación | Prompt `criterios_aceptacion(historia)` | No | `prompts/criterios/v3.1.txt` (Lab 09) | Reutiliza el prompt v3.1 del Lab 09 sin copiarlo: el servidor lee el archivo versionado |

**Lo que NO se expone** (mínimo privilegio): confirmar o pagar pedidos, cambiar estados de un subpedido,
editar precios o stock, las reglas de pago (`pagos/`), los datos de contacto de clientes y comerciantes y
cualquier ruta del sistema de archivos como parámetro. Todo eso mueve dinero o datos personales y sigue
pasando por la PWA, con su usuario y su rol.

## 2. Descripciones escritas ANTES de programar

El modelo elige la herramienta y sus argumentos solo con el nombre, la descripción y el esquema. Por eso cada
descripción dice qué hace, el formato de cada parámetro, los valores válidos y qué devuelve.

| Herramienta | Descripción (resumen de la que lee el modelo) | Parámetros y valores válidos | Devuelve |
|-------------|-----------------------------------------------|------------------------------|----------|
| `buscar_producto` | Busca productos por parte del nombre en la vitrina de un mercado; solo publicados y con stock > 0 | `texto`: 2 a 40 caracteres, sin distinguir mayúsculas; `mercado`: `SAN_CAMILO` (defecto), `ALTIPLANO`, `RIO_SECO`; `puesto` opcional (`"12"`): solo sus productos, y entonces `texto` puede ir vacío | Lista (máx. 20) con producto, puesto, nombre del puesto, precio, unidad y stock |
| `pedidos_por_puesto` | Subpedidos que debe preparar un puesto, del más reciente al más antiguo | `puesto`: 1 a 3 dígitos (`"12"`); `estado` opcional: `PENDIENTE`, `RECIBIDO`, `LISTO`, `RECHAZADO`, `RECOGIDO`, `ENTREGADO`, `ANULADO` | Lista (máx. 20) con pedido, fecha, estado, productos y subtotal |
| `liquidacion_por_puesto` | Vendido, comisión y abono por puesto entre dos fechas; solo pedidos cobrados | `inicio`, `fin`: `AAAA-MM-DD`, inclusive, `inicio <= fin`; `mercado` como arriba | Objeto: `inicio`, `fin`, `mercado`, `tasa_comision`, `pedidos_contados`, `puestos{vendido, comision, abono}`, `comision_total` |
| `ejecutar_pruebas` | Corre `pytest tests` y devuelve el resumen | ninguno | Texto, por ejemplo `128 passed, 1 skipped` |
| ★ `registrar_pedido_borrador` | Crea un pedido BORRADOR (estado CREADO); no reserva stock ni cobra | `cliente`: 3 a 60 caracteres; `celular`: 9 dígitos que empiezan con 9, sin espacios; `lineas`: 1 a 10 `{producto, puesto, cantidad > 0}`; `entrega`: `RECOJO_MERCADO` o `DELIVERY`; `distrito` obligatorio con delivery; `mercado` | Objeto: `borrador`, `estado`, `subtotal`, `costo_envio`, `total`, `lineas`, `aviso` |

Errores de entrada: toda entrada inválida lanza `ToolError` con un mensaje que **explica cómo corregir**
(por ejemplo, «Mercado desconocido 'San Camilo'. Valores válidos: ALTIPLANO, RIO_SECO, SAN_CAMILO»), para que
el modelo se corrija en el siguiente paso.

## 3. Por qué la herramienta de escritura no puede causar daño irreversible

1. **Solo crea.** Abre el archivo con el modo `"x"` de Python: si `BORRADOR-NN.json` ya existe, falla en vez
   de sobrescribir. No hay herramienta para editar ni borrar.
2. **No mueve dinero ni stock.** El pedido queda en el estado `CREADO` del dominio (patrón State): no se
   reservan productos ni se cobra. Confirmar y pagar sigue ocurriendo en la PWA, por el cliente, con Yape o Plin.
3. **No acepta rutas.** La carpeta de borradores es configuración del servidor (`--borradores`), no un
   parámetro que el modelo pueda elegir.
4. **Valida contra el dominio.** El producto debe estar visible en la vitrina de ese puesto y mercado, la
   cantidad no puede superar el stock y el celular debe tener el formato peruano. Un borrador inválido no se crea.
5. **Está marcada.** `readOnlyHint=false`, `destructiveHint=false`, `idempotentHint=false`: el host pide permiso
   al usuario antes de ejecutarla, y el agente del Lab 10 exige aprobación humana (E4).
6. **Se deshace borrando un archivo.** El peor caso es un borrador de más, que nadie paga y se descarta.

## 4. Actualización en E6 (optimización del catálogo)

Después de medir el tráfico real (`agentes/mcp/protocolo.md`) se quitó `ejecutar_pruebas` del servidor: es una
herramienta del equipo de desarrollo, no del negocio, y ocupaba ~105 tokens en cada llamada al modelo sin
usarse. Los valores válidos de `mercado`, `estado` y `entrega` pasaron de la descripción al esquema (`enum`).
El catálogo bajó de ~1 207 a ~747 tokens (−38 %) y el agente siguió eligiendo bien las herramientas.
