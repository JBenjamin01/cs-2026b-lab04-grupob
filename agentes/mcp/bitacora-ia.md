# Bitácora de IA — Laboratorio 11 (servidor MCP)

Asistente: **Claude** (Anthropic), usado para diseñar el catálogo, escribir el servidor, el adaptador, las
herramientas de análisis y el auditor, y como «cerebro» del agente del Lab 10 en modo interactivo
(`ModeloInteractivo`: sus decisiones quedaron grabadas en `trayectorias/` sin editarlas). Todo el código
propuesto se ejecutó y se probó antes de aceptarlo. No se usó clave de API.

| # | Fecha | Entregable | Qué propuso o hizo la IA | Qué verificamos | Decisión |
|---|-------|------------|--------------------------|-----------------|----------|
| 1 | 24/11 | E1: catálogo | Exponer también `confirmar_pedido` y `cambiar_estado_subpedido`, «para que la gerencia lo haga desde el IDE» | Ambas mueven dinero o el estado de un pedido real y no se pueden deshacer desde el chat | **Rechazada.** Mínimo privilegio: una sola escritura, `registrar_pedido_borrador`, que solo crea un borrador en estado CREADO |
| 2 | 24/11 | E2: servidor | Primer esqueleto con `from mcp.server.fastmcp import FastMCP`, la API del SDK v1 | Con `mcp` 2.3.0 falla al importar: «FastMCP was renamed to MCPServer» | **Corregida:** `from mcp.server.mcpserver import MCPServer`, como en la guía. Los libros describen la versión 2025; manda la especificación vigente |
| 3 | 24/11 | E2: servidor | **Sugerencia de código que tuvimos que corregir:** guardar el borrador con `open(BORRADORES / f"{codigo}.json", "w")` | Con `"w"`, si dos llamadas calculan el mismo número (o alguien deja un archivo con ese nombre), el segundo borrador **sobrescribe** al primero: la herramienta «que solo crea» podía destruir datos | **Corregida:** modo `"x"`, que falla si el archivo existe. Lo fija `test_registrar_pedido_borrador_solo_crea_archivos_nuevos` (con un `BORRADOR-01.json` previo que no debe cambiar) |
| 4 | 24/11 | E3: pruebas | Dar por hecho que el `\d{3}` del servidor era lo que rechazaba `sancamilo://adr/../../secretos` | Al probar en MCP Inspector, el error llega antes: el SDK no deja que `{numero}` capture `/` ni `..` (`ResourceSecurity`) y responde *Unknown resource* | **Aceptada con matiz:** hay dos defensas, y las pruebas cubren ambas (`..`, `..%2F`, `abc`, `0011`). Documentado en `pruebas/inspector.md` |
| 5 | 25/11 | E4: adaptador | Conectar el cliente MCP con `loop.run_until_complete(cliente.__aenter__())` y cerrarlo con otro `run_until_complete(...__aexit__())` | Al cerrar: `RuntimeError: Attempted to exit cancel scope in a different task` (anyio exige entrar y salir en la misma tarea) | **Corregida:** una sola tarea dueña del cliente atiende las llamadas desde una cola (`agente/herramientas_mcp.py`) |
| 6 | 25/11 | E4: consulta 01 | Como «cerebro» del agente, buscó con `mercado="San Camilo"` | El servidor devolvió `isError: true` con los valores válidos | **Aceptado como evidencia:** el agente se corrigió solo en el paso siguiente. No se editó la trayectoria |
| 7 | 26/11 | E6: catálogo | Quitar `ejecutar_pruebas`, pasar los valores válidos a `Literal` (enum) y acortar las descripciones | Catálogo ~1 207 → ~747 tokens (−38 %); el agente eligió las mismas herramientas en 5 pasos y sin error | **Aceptada**, con una cautela: los errores del esquema ahora los redacta pydantic, en inglés. Se agregó un presupuesto de 800 tokens como prueba |
| 8 | 27/11 | E7: maxLength | Poner límites exactos: puesto 3 y celular 9 caracteres | 2 pruebas fallaron: «doce» y «958 123 456» recibían un error genérico del SDK y se perdía el mensaje útil del dominio | **Corregida:** holgura (5 y 15). El esquema limita la carga; el dominio valida el formato y explica cómo corregir |
| 9 | 27/11 | E7: secretos | Revisar secretos con `git grep -iE "api[_-]?key\|password\|secret\|token"` | 23 archivos marcados: todos por la palabra «tokens» (costo de contexto). Falsos positivos | **Corregida:** patrón con asignación (`api_key=`, `password:`, `sk-…`): 0 coincidencias. Anotado en `seguridad.md` |
| 10 | 01/12 | Reto B: MRTR | Dejar que el SDK resolviera la falta de capacidad `elicitation` por su cuenta | El SDK responde un error de JSON-RPC en inglés («Client did not declare the form elicitation capability…»), que el modelo no recibe como observación útil | **Corregida:** el resolver revisa la capacidad y lanza un `ToolError` en castellano; sin confirmación no hay escritura. También se descubrió que el `requestState` ata la confirmación a los argumentos: se agregaron pruebas de estado alterado, reutilizado y de precio que cambia entre vueltas (`reto-mrtr.md`) |

## Prompts de apoyo usados con la IA

```
Actúa como revisor de un servidor MCP. Te paso el catálogo (tools/list) [pegar]. Para cada herramienta dime:
¿se entiende sin leer el código?, ¿qué parámetros aceptan texto libre sin límite?, ¿alguna escribe sin
decirlo en sus anotaciones? No propongas herramientas nuevas.
```

```
Eres el agente analista de San Camilo en Línea. Responde SOLO con el JSON del protocolo
{"pensamiento": ..., "accion": ..., "args": {...}} o {"pensamiento": ..., "final": ...}.
[pegar el objetivo y la última observación que muestra analista_mcp.py --interactivo]
```

Ningún prompt, trayectoria ni traza contiene datos personales reales, credenciales ni claves de API: los
clientes y comerciantes son ficticios y los celulares de los puestos son `900000…`.
