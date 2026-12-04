# ADR-011: Exposición de San Camilo en Línea mediante un servidor MCP

- Estado: Aceptado
- Fecha: 2026-11-28
- Decisores: Jhonatan Benjamin Mamani Céspedes, Jafet Martin Llave Aguilar
- Relacionado con: ADR-005 (Adapter y Strategy), ADR-006 (reglas de mercado como datos), ADR-010 (sistema
  agéntico), Lab 09 (prompts como código)

## Contexto

En el Lab 10 las herramientas del agente estaban escritas dentro de su propio código. Ahora queremos que el
asistente del IDE del equipo (VS Code + Copilot o Claude Code), la gerencia de los mercados y el agente del
Lab 10 consulten productos, subpedidos y liquidaciones con **las mismas** herramientas, sin reescribirlas para
cada uno: con 3 consumidores y 1 fuente serían 3 integraciones a medida (N × M); con un protocolo común son
1 servidor + 3 clientes (N + M). Las herramientas tocan reglas de dinero (comisión y abonos de los issues 01 y
03) y datos de clientes, así que el riesgo de exponer de más es real.

## Alternativas consideradas

1. **API REST directa** sobre el dominio: sirve a la PWA, pero cada host de IA necesitaría un adaptador propio
   (N × M), el modelo no descubre las operaciones en tiempo de ejecución y no hay anotaciones de lectura o
   escritura que el host pueda usar para pedir permiso. La PWA sigue usando su API; no se reemplaza.
2. **Function calling dentro del agente** (lo del Lab 10): simple y sin procesos extra, pero las herramientas
   quedan atadas a ese agente; Copilot o Claude Code no las ven, y habría que copiarlas.
3. **Servidor MCP remoto por Streamable HTTP:** permite compartirlo entre equipos, pero exige autenticación
   (OAuth 2.1), un despliegue y exponer datos en la red. No se hizo (reto A).
4. **Servidor MCP local por stdio, mínimo y auditado:** elegida.

## Decisión

- **Qué se expone:** 4 herramientas —`buscar_producto`, `pedidos_por_puesto`, `liquidacion_por_puesto` (solo
  lectura) y ★ `registrar_pedido_borrador`, la única que escribe y solo **crea** un borrador en estado CREADO—,
  4 recursos (`sancamilo://puestos`, `sancamilo://pedidos/estados` y las plantillas `mercados/{codigo}` y
  `adr/{numero}`) y 2 prompts (`oferta_del_dia` y `criterios_aceptacion`, que reutiliza el prompt v3.1 del
  Lab 09). Las herramientas llaman al código de dominio (`vitrina`, `Pedido`, `liquidacion`, `ReglasMercado`):
  no duplican su lógica.
- **Qué NO se expone:** confirmar o pagar pedidos, cambiar estados, precios o stock, los pagos y los datos de
  contacto. Tampoco rutas como parámetros.
- **Transporte:** stdio (el host lanza el servidor como subproceso; no hay red).
- **Protocolo:** especificación **2026-07-28**, SDK oficial `mcp` 2.x (`MCPServer`). Sin `initialize` ni sesión:
  `server/discover` y la versión en el `_meta` de cada petición. El servidor también acepta clientes antiguos
  (`initialize`, 2025-11-25), como MCP Inspector 2.17.
- **Contratos:** salida estructurada (`TypedDict`) en la liquidación y el borrador; valores válidos como `enum`
  y `maxLength` en todo texto libre; errores de negocio como `isError: true` con un mensaje que explica cómo
  corregir; presupuesto de **800 tokens** para el catálogo (prueba automática).
- **Controles de seguridad:** exactamente una escritura, anotada (`readOnlyHint=false`, `destructiveHint=false`) y
  con modo de archivo `"x"` (nunca sobrescribe); plantillas de recursos que rechazan `..` y `/`; aprobación
  humana de la escritura en el host y en la política del agente; datos ficticios y ninguna clave en el código
  ni en la configuración de los hosts; servidores de terceros auditados antes de conectarlos
  (`cliente/auditar.py`, con 2 reglas nuevas del grupo).
- **Confirmación en el servidor (reto B, agregado el 01/12):** `registrar_pedido_borrador` responde primero
  `input_required` (MRTR, 2026-07-28) con el resumen del borrador y solo escribe cuando el cliente reintenta con
  la confirmación del usuario y el `requestState` sellado. Un cliente sin la capacidad `elicitation` no puede
  escribir (`agentes/mcp/reto-mrtr.md`).

## Consecuencias

- (+) Un solo servidor sirve al agente del Lab 10 (sin cambiar su núcleo, contrato ni política: solo un
  adaptador), a MCP Inspector y a los hosts del IDE (`.mcp.json`, `.vscode/mcp.json`).
- (+) 46 pruebas de contrato sin LLM ni red (59 con las del reto B) fijan el catálogo, la única escritura, los errores y los recursos.
- (+) El tráfico JSON-RPC real se captura con el espía y genera solo el diagrama de secuencia y las métricas.
- (+) Optimizar el catálogo redujo su costo de ~1 207 a ~747 tokens (−38 %) sin que el agente eligiera peor.
- (−) El arranque del servidor cuesta ~0,75 s (`server/discover`) cada vez que un host lo lanza.
- (−) Los mensajes de validación del esquema los redacta el SDK, en inglés.
- (−) Los límites de longitud agregaron ~47 tokens al catálogo (794 de 800): la seguridad también ocupa contexto.
- (−) Las anotaciones son pistas: nuestra política solo deriva permisos de las de **nuestro** servidor.
- (−) El auditor por patrones no detecta una instrucción parafraseada; se combina con revisión humana.
- (+) Reto B: la confirmación ya no depende del diálogo de permisos de cada host; no se puede reutilizar ni falsificar.
- (−) Reto B: cada escritura cuesta 2 `tools/call`, y los hosts sin `elicitation` ya no pueden crear borradores.
