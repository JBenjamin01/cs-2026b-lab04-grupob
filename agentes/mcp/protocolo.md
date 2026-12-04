# Análisis del protocolo y del costo de contexto (Lab 11, E6)

Fuente: el tráfico JSON-RPC **real** que guardó el espía (`cliente/espia.py`) mientras el agente del Lab 10
resolvía la consulta 01 (E4), antes y después de optimizar el catálogo. Todo se calcula con:

```bash
python agentes/mcp/cliente/traza_mcp.py agentes/mcp/trazas/consulta-01/v1      # secuencia.mmd/.png + metricas.json/.png
python agentes/mcp/cliente/traza_mcp.py agentes/mcp/trazas/consulta-01/v2
python agentes/mcp/cliente/traza_mcp.py comparar agentes/mcp/trazas/consulta-01/v1 agentes/mcp/trazas/consulta-01/v2
python agentes/mcp/cliente/traza_mcp.py protocolo                               # cliente actual frente a cliente antiguo
```

Tokens: aproximación de 4 caracteres por token (la misma del Lab 10). El costo del catálogo es lo que el host
envía al modelo **en cada llamada**: nombre, descripción e `inputSchema` de cada herramienta.

## 1. La secuencia se documenta sola

El diagrama se generó desde `trazas/consulta-01/v1/mcp_trafico.jsonl` (no se dibujó a mano) y se renderizó con
mermaid-cli:

![Secuencia real de la consulta 01 (v1)](trazas/consulta-01/v1/secuencia.png)

## 2. Lectura de la traza (v1, catálogo de E4)

| Pregunta | Respuesta según la traza |
|----------|--------------------------|
| ¿Cuántos mensajes? | **14** mensajes JSON-RPC (7 peticiones y 7 respuestas), **13 142 bytes**, para responder la consulta |
| ¿Cómo empieza? | Con `server/discover`, **sin `initialize`**: cada petición lleva en `_meta` la versión `2026-07-28`, el `clientInfo` (`agente-lab10`) y las capacidades del cliente |
| ¿Dónde se va el tiempo? | En arrancar el servidor: **784 ms** en `server/discover` (Python importa el SDK, el dominio y carga los datos). Cada llamada posterior tarda **1,5 a 2,7 ms** por stdio |
| ¿Cuánto contexto cuesta el catálogo? | **~1 207 tokens** las 5 herramientas, en cada llamada al modelo; la respuesta de `tools/list` pesa 7 114 bytes (incluye los `outputSchema`) |
| ¿Hubo errores? | **1, de negocio** (`isError: true`, mercado «San Camilo»), y el agente se corrigió solo en el siguiente paso. 0 errores de JSON-RPC |
| ¿Y el humano? | La aprobación de la escritura ocurre en el host, antes de `tools/call registrar_pedido_borrador`: no viaja por el protocolo (nota en el diagrama) |

![Métricas v1](trazas/consulta-01/v1/metricas.png)

## 3. Optimización del catálogo (v2)

Lo que se cambió en `servidor_mcp/sancamilo_mcp.py`:

1. **Se quitó `ejecutar_pruebas`.** Es una herramienta del equipo de desarrollo, no del negocio: ningún usuario
   del IDE ni la gerencia la necesita para consultar ventas o pedidos, el agente del Lab 10 ya tiene la suya y
   tarda cerca de un segundo. Ocupaba ~105 tokens en cada llamada sin usarse nunca.
2. **Los valores válidos pasaron de la descripción al esquema.** `mercado`, `estado` y `entrega` son ahora
   `Literal[...]`, que el SDK publica como `enum` en el `inputSchema`. El modelo los ve igual, el host los puede
   validar antes de llamar y la descripción ya no los repite.
3. **Descripciones breves.** Una o dos frases: qué hace, la regla que importa y qué devuelve. Se quitó lo que el
   esquema ya dice (tipos, valores por defecto, nombres de los campos).
4. **Las líneas del borrador tienen tipo** (`LineaBorrador`: `producto`, `puesto`, `cantidad`, los tres
   obligatorios). Esto **agrega** tokens a esa herramienta, pero quita ambigüedad en la única que escribe.

![Catálogo antes y después](img/catalogo_v1_v2.png)

| Medida | v1 (E4) | v2 (E6) | Cambio |
|--------|---------|---------|--------|
| Herramientas | 5 | 4 | −1 |
| Tokens del catálogo por llamada al modelo | ~1 207 | **~747** | **−38 %** |
| Bytes de la respuesta `tools/list` | 7 114 | 4 967 | −30 % |
| Catálogo tal como lo ve el agente (`catalogo()`) | 4 526 car. | 2 544 car. | −44 % |
| Pasos del agente para la misma consulta | 6 | 5 | −1 |
| Errores de herramienta | 1 | 0 | −1 |
| Mensajes / bytes de la sesión | 14 / 13 142 | 12 / 10 348 | −2 / −21 % |
| Contexto final del agente | 9 041 car. | 6 501 car. | −28 % |
| Latencia de `server/discover` | 784 ms | 757 ms | igual (arranque de Python) |

![Métricas v2](trazas/consulta-01/v2/metricas.png)

## 4. ¿Siguió el agente eligiendo bien las herramientas?

Sí. Con el catálogo v2 el agente usó las mismas herramientas en el mismo orden (recurso del mercado →
`buscar_producto` ×2 → `registrar_pedido_borrador` con aprobación humana) y llegó al mismo borrador (S/ 24.60).
Esta vez **no** se equivocó con el mercado: en su pensamiento del paso 2 cita el `enum` del esquema
(`trayectorias/consulta-01/v2/analista.json`). Ninguna herramienta quedó sin elegir por tener una descripción
más corta.

Dos cautelas:

- **Una ejecución no prueba que el error desaparezca siempre.** Lo aprendimos en el Lab 09 (no determinismo):
  harían falta varias ejecuciones con varias consultas para afirmarlo.
- **Los mensajes de error del esquema son del SDK, en inglés.** Antes el servidor respondía «Mercado
  desconocido 'San Camilo'. Valores válidos: …»; ahora es pydantic quien responde «Input should be
  'SAN_CAMILO', 'ALTIPLANO' or 'RIO_SECO'». Siguen diciendo cómo corregir (lo comprueba
  `test_los_errores_de_entrada_explican_como_corregir`), pero son menos amables para el usuario final.

Para que el catálogo no vuelva a crecer sin que nadie lo note, se agregó una **fitness function de contexto**:
`test_el_catalogo_cabe_en_el_presupuesto_de_contexto` falla si el catálogo supera **800 tokens**.

## 5. El mismo servidor con un cliente actual y con uno antiguo

`python agentes/mcp/cliente/traza_mcp.py protocolo` hace la misma sesión corta (listar herramientas y una
búsqueda) dos veces, a través del espía (`trazas/protocolo/`):

| Host que se conecta | Mensajes capturados (host → servidor) | Lectura |
|---------------------|----------------------------------------|---------|
| Cliente actual (`mode="auto"`, protocolo 2026-07-28) | `server/discover` → `tools/list` → `tools/call` (6 mensajes) | Sin sesión: cada petición es autocontenida y lleva su versión en `_meta`; cualquier instancia detrás de un balanceador podría atenderla |
| Cliente antiguo (`mode="legacy"`, versión 2025-11-25) | `initialize` → `notifications/initialized` → `tools/list` → `tools/call` (7 mensajes) | El mismo servidor sigue aceptando hosts que aún no se actualizan. MCP Inspector 2.17 se conecta así (E3) |
