# Evidencias de MCP Inspector (Lab 11, E3)

Comando (desde la raíz del repositorio; requiere Node.js 18+):

```bash
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/sancamilo_mcp.py
```

Versión usada: **MCP Inspector 2.17.0**. El Inspector abre la interfaz en `http://127.0.0.1:6274` con un token
de acceso. Al conectar, el panel *Messages* muestra la etiqueta **LEGACY** y la versión **MCP 2025-11-25**: el
Inspector todavía saluda con `initialize` → `notifications/initialized`. Nuestro servidor (SDK `mcp` 2.3.0,
especificación 2026-07-28) lo acepta igual, así que un host que aún no se actualiza puede usarlo (Tabla 9 de la guía).

Se verificaron las tres cosas que pide el Paso 5: que cada descripción se entienda sin leer el código, que un
argumento inválido devuelva un error útil y que el recurso plantilla `sancamilo://adr/{numero}` rechace rutas.

## Captura 1 — Catálogo

![Catálogo en MCP Inspector](img/inspector-1-catalogo.png)

- Aparecen las **5 herramientas** con su título para el usuario. El Inspector las ordena por título; el servidor
  las publica siempre en el mismo orden (lo comprueba `test_catalogo_estable_y_documentado`).
- La descripción de `buscar_producto` se entiende sin abrir el código: qué hace, el formato de `texto`, los
  valores válidos de `mercado` y qué devuelve. La insignia **READ-ONLY** sale de la anotación `readOnlyHint`.
- El formulario se arma solo con el `inputSchema`: `Texto`, `Mercado` (con el valor por defecto `SAN_CAMILO`) y
  `Puesto`. Ninguno lleva asterisco: se puede buscar por texto, por puesto o por ambos, y el servidor exige al
  menos uno («Indique texto (2 a 40 caracteres) o el número de puesto»).
- Observación para E6: la descripción es larga (845 caracteres) y repite cosas que el esquema ya dice.

## Captura 2 — Llamada correcta

![Llamada correcta a buscar_producto](img/inspector-2-llamada-correcta.png)

- `buscar_producto(texto="papa")` devuelve 2 productos en 49 ms: papa blanca (puesto 27) y papa amarilla
  (puesto 41). **No aparece la papa amarilla del puesto 27**, que tiene stock 0: el servidor usa
  `catalogo.vitrina.buscar_productos`, la función corregida en el issue 02 del Lab 10, en vez de repetir el filtro.
- El panel *Structured Output* muestra el `structuredContent` (`{"result": [...]}`) que un host puede procesar
  sin interpretar texto.
- En *Messages*, la petición `TOOLS/CALL buscar_producto` aparece como **OK**.

## Captura 3 — Llamada con error de negocio

![Error útil en pedidos_por_puesto](img/inspector-3-error.png)

- `pedidos_por_puesto(puesto="12", estado="ENVIADO")` devuelve **Tool Error**: «Estado desconocido 'ENVIADO'.
  Valores válidos: PENDIENTE, RECIBIDO, LISTO, RECHAZADO, RECOGIDO, ENTREGADO, ANULADO». El mensaje le dice al
  modelo cómo corregirse en el siguiente paso.
- Detalle importante: en el panel *Messages* la misma llamada figura como **OK**. Es un resultado con
  `isError: true` (error de negocio que el modelo lee), **no** un error de JSON-RPC.

## Captura 4 (adicional) — El recurso plantilla rechaza una ruta

![El recurso plantilla rechaza ../../secretos](img/inspector-4-recurso-rechaza-ruta.png)

- Con `numero = ../../secretos`, el Inspector envía `sancamilo://adr/..%2F..%2Fsecretos` y recibe **Read
  Error: Unknown resource**. En *Messages* la petición `RESOURCES/READ` figura como **ERROR**: aquí sí es un
  error de protocolo (JSON-RPC), porque la URI no corresponde a ningún recurso.
- Dos defensas actúan: el SDK no deja que `{numero}` capture `/` ni `..` (`ResourceSecurity` por defecto), y el
  servidor solo acepta 3 dígitos (`\d{3}`) y busca dentro de `docs/architecture/adr/`. Con `001` devuelve el
  ADR-001 (lo comprueba `test_recurso_plantilla_acepta_un_adr_existente`).

## Lista de verificación del checkpoint

- [x] Las pruebas pasan sin LLM ni red: `python -m pytest -q agentes/mcp/pruebas` → 23 passed.
- [x] Cada descripción se entiende sin leer el código (captura 1).
- [x] La escritura está anotada: `registrar_pedido_borrador` no muestra READ-ONLY y sus anotaciones son
      `readOnlyHint=false`, `destructiveHint=false`, `idempotentHint=false`.
