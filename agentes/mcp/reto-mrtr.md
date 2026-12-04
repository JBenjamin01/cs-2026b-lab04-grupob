# Reto opcional B — Peticiones de varias vueltas (MRTR, especificación 2026-07-28)

**Objetivo de la guía:** que la herramienta de escritura devuelva un resultado `input_required` para pedir
confirmación al usuario antes de crear el registro, y probarlo con un cliente.

## 1. Qué cambió

Antes, `registrar_pedido_borrador` creaba el archivo en la primera llamada; la única protección era que el
**host** pidiera permiso (y eso depende de cada host). Ahora el **servidor** también pregunta, y lo hace con
el mecanismo nuevo de la especificación 2026-07-28: el protocolo no tiene sesión, así que el servidor no puede
enviar una petición `elicitation/create` en medio de la llamada (como en 2025). En su lugar responde el
`tools/call` con un resultado `input_required` y el cliente vuelve a llamar con la respuesta.

| Vuelta | Host → servidor | Servidor → host | ¿Se escribe? |
|--------|-----------------|-----------------|--------------|
| 1 | `tools/call registrar_pedido_borrador` con los argumentos | `resultType: "input_required"` con `inputRequests` (una pregunta `elicitation/create` con el resumen del borrador y un formulario `{confirmar: boolean}`) y un `requestState` sellado | **No** |
| — | El host muestra la pregunta; el usuario responde | — | — |
| 2 | El **mismo** `tools/call` + `inputResponses` (la respuesta) + el `requestState` sin tocar | `resultType: "complete"` con el borrador creado, o `DESCARTADO` si el usuario dijo que no | Solo si el usuario confirmó |

## 2. Implementación (`servidor_mcp/sancamilo_mcp.py`)

```python
class Confirmacion(BaseModel):
    confirmar: bool = Field(description="true para crear el pedido borrador; false para descartarlo")

def _pedir_confirmacion(cliente, celular, lineas, entrega, distrito, mercado, ctx: Context):
    pedido, _, cliente = _armar_borrador(cliente, celular, lineas, entrega, distrito, mercado)  # valida, NO escribe
    if ctx.client_capabilities is None or ctx.client_capabilities.elicitation is None:
        raise ToolError("Esta herramienta pide confirmación al usuario antes de escribir (MRTR) y su cliente no "
                        "declara la capacidad elicitation: no se creó ningún borrador")
    return Elicit(resumen_borrador(pedido, cliente, celular), Confirmacion)

@mcp.tool(...)
def registrar_pedido_borrador(cliente, celular, lineas, entrega, distrito, mercado,
                              confirmacion: Annotated[ElicitationResult[Confirmacion],
                                                      Resolve(_pedir_confirmacion)] = None) -> Borrador:
    pedido, reglas, cliente = _armar_borrador(...)
    if not (isinstance(confirmacion, AcceptedElicitation) and confirmacion.data.confirmar):
        return {... "estado": "DESCARTADO", "aviso": "El usuario respondió que no: no se creó ningún archivo."}
    return _guardar_borrador(pedido, {...})          # modo "x": nunca sobrescribe
```

- `Resolve(...)` es la inyección de dependencias del SDK v2: el parámetro `confirmacion` **no aparece en el
  `inputSchema`** (el modelo no puede llenarlo ni falsificarlo) y lo llena el servidor ejecutando el resolver.
- El resolver devuelve `Elicit(mensaje, esquema)`. Con un cliente 2026-07-28, el SDK lo convierte en el
  resultado `input_required` y guarda en el `requestState` lo que ya se preguntó. Con un cliente antiguo
  (2025-11-25) envía la petición `elicitation/create` clásica en medio de la llamada: el mismo código sirve a
  los dos.
- **Primero se valida, después se pregunta:** con datos inválidos (celular con espacios, producto agotado) se
  devuelve el error de siempre y no se molesta al usuario.
- **Sin capacidad elicitation, no hay escritura.** El SDK por defecto respondería un error de JSON-RPC en inglés;
  el resolver lo revisa antes y devuelve un `isError` en castellano que el modelo puede leer.
- El catálogo no creció: siguió en **~794 tokens** (presupuesto 800), porque el parámetro de confirmación no
  viaja al modelo.

## 3. Pruebas con un cliente (`pruebas/test_mrtr.py`, 13 pruebas)

| Prueba | Qué demuestra |
|--------|---------------|
| `test_la_primera_vuelta_es_input_required_y_no_escribe` | Con `allow_input_required=True` se ve el resultado crudo: `InputRequiredResult`, una pregunta con «Total S/ 24.60», formulario `{confirmar}`, `requestState` y **ningún archivo** |
| `test_la_segunda_vuelta_con_la_confirmacion_crea_el_borrador` | Reintento manual con `inputResponses` + `requestState` → `BORRADOR-01` con `confirmado_por: usuario (MRTR)` |
| `test_el_cliente_del_sdk_maneja_las_dos_vueltas_solo` | Con `elicitation_callback`, `Client.call_tool` hace las dos vueltas y pregunta **una sola vez** |
| `test_si_el_usuario_no_confirma_no_se_crea_nada` (3 casos) | `confirmar=false`, `decline` y `cancel` → `DESCARTADO`, sin archivo y sin `isError` (el usuario decidió) |
| `test_un_cliente_sin_elicitation_no_puede_escribir` | `isError` explicativo y ningún archivo |
| `test_los_datos_invalidos_se_rechazan_antes_de_preguntar` | El error del celular llega sin ninguna pregunta al usuario |
| `test_un_request_state_alterado_se_rechaza` | Cambiar 6 caracteres del estado → error de protocolo «Invalid or expired requestState» |
| `test_la_confirmacion_no_sirve_para_otro_pedido` | El «sí» de Carmen con los argumentos de otra persona → rechazado: el estado está atado a la petición |
| `test_si_el_total_cambia_entre_vueltas_se_vuelve_a_preguntar` | Si la palta sube a S/ 10 entre vueltas, el servidor **vuelve a preguntar** con «Total S/ 25.60»: el usuario confirma exactamente lo que vio |
| `test_el_parametro_de_confirmacion_no_aparece_en_el_catalogo` | El modelo no puede auto-confirmar |
| `test_el_agente_del_lab10_responde_la_confirmacion_por_stdio` | `HerramientasMCP(..., confirmar=...)` responde la pregunta por stdio con el servidor real |

Las pruebas de contrato anteriores se adaptaron: las que crean borradores usan un cliente que responde «sí».

## 4. Cliente de demostración y tráfico real

```bash
python agentes/mcp/cliente/confirmar_mrtr.py                  # responda s o n en la consola
python agentes/mcp/cliente/confirmar_mrtr.py --respuesta s    # reproduce trazas/reto-mrtr/acepta/
python agentes/mcp/cliente/confirmar_mrtr.py --respuesta n    # reproduce trazas/reto-mrtr/rechaza/
python agentes/mcp/cliente/traza_mcp.py agentes/mcp/trazas/reto-mrtr/acepta
```

![Secuencia MRTR real](trazas/reto-mrtr/acepta/secuencia.png)

Lectura de la traza (`trazas/reto-mrtr/acepta/mcp_trafico.jsonl`): 2 `tools/call` para una sola escritura. La
primera respuesta pesa 1 127 bytes y trae la pregunta y el `requestState`; el reintento (1 042 bytes) repite los
argumentos y agrega `inputResponses` y el estado. Cada vuelta tarda ~5 ms en el servidor; el tiempo del humano
no viaja por el protocolo. Con «n» (`rechaza/`) el tráfico tiene la misma forma, pero la respuesta final es
`DESCARTADO` y no se crea ningún archivo. Después de la llamada, el cliente del SDK pide `tools/list` por su cuenta
(para conocer el catálogo y su `outputSchema`).

## 5. El agente del Lab 10 con las dos capas (variante v3)

```bash
cd agentes
python analista_mcp.py 01             # v3: aprobación de la política (s) + confirmación del servidor (s)
python analista_mcp.py 01 --humano    # ustedes responden las dos preguntas
```

La consulta 01 se resolvió en 5 pasos, igual que en v2, pero la escritura pasó por **dos humanos en el circuito
de distinta naturaleza** (`trazas/consulta-01/v3/consola.txt` y `secuencia.png`):

1. **Lado del host:** la política del agente (Lab 10, ampliada en E4) bloquea `registrar_pedido_borrador`
   hasta que el revisor responde «s». Protege al usuario de lo que decide el **modelo**.
2. **Lado del servidor:** el servidor devuelve `input_required` con el resumen exacto (líneas, envío y total
   S/ 24.60) y solo escribe con la confirmación. Protege al **dueño de los datos** aunque el host no pida permiso.

## 6. Ventajas, costos y límites

- (+) La confirmación ya no depende de que cada host implemente bien su diálogo de permisos: la exige el servidor.
- (+) El `requestState` sellado impide reutilizar o falsificar una confirmación, y un cambio de datos entre vueltas obliga a preguntar de nuevo.
- (+) El servidor no guarda estado entre vueltas: todo viaja en el `requestState`, así que sigue siendo apto para varias instancias detrás de un balanceador.
- (−) Un host que no declare la capacidad `elicitation` ya no puede crear borradores (antes sí). Es intencional: sin confirmación no hay escritura. Hay que verificar la versión del host antes de la demostración.
- (−) Una escritura cuesta 2 `tools/call` en lugar de 1 (≈ +1 KB por el estado y la pregunta).
- (−) Con el agente, el humano responde dos veces; para un uso real, el host podría mostrar la pregunta del servidor como su único diálogo de permiso.
