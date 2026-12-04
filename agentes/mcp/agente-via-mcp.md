# El agente del Lab 10 usando el servidor MCP (Lab 11, E4)

## Qué cambió y qué no

| Pieza del Lab 10 | En el Lab 11 |
|------------------|--------------|
| `agente/nucleo.py` (bucle ReAct como máquina de estados) | **Sin cambios** |
| `agente/contrato.py` (JSON de cada decisión) | **Sin cambios** |
| `agente/modelos.py` (`ModeloGrabado`, `ModeloInteractivo`) | **Sin cambios** |
| `agente/herramientas.py` (herramientas escritas dentro del agente) | Se reemplaza por `agente/herramientas_mcp.py`, un **adaptador** (patrón Adapter del Lab 07) con la misma interfaz: `catalogo()` y una función por herramienta. Cada llamada viaja como JSON-RPC al servidor `sancamilo` |
| `agente/politica.py` | Se amplía con `requieren_aprobacion` y `aprobar_accion`: el analista deriva de las anotaciones MCP qué herramientas escriben y exige aprobación humana para ellas. Las 28 pruebas del Lab 10 siguen en verde |

El agente **descubre** las herramientas en tiempo de ejecución (`tools/list`): no las conoce de antemano. Los
recursos los expone el host (decisión de la aplicación) como una herramienta extra, `leer_recurso(uri)`.

## La consulta de negocio

> La clienta Carmen Q. (celular 958 123 456) pidió por WhatsApp 2 kg de papa amarilla y 1 kg de palta fuerte,
> con delivery a Cayma, al Mercado San Camilo. Verifica qué puestos tienen esos productos con stock, cuánto
> costará el envío y deja registrado el pedido borrador para que ella lo confirme y pague en la PWA.

Necesita un recurso, 2 herramientas de lectura y la de escritura. El «cerebro» fue el asistente Claude en modo
interactivo (`ModeloInteractivo`): sus decisiones quedaron grabadas en
`trayectorias/consulta-01/v1/analista.json` sin editarlas. Las herramientas se ejecutaron **de verdad** en el
servidor MCP, a través del espía, que guardó el tráfico en `trazas/consulta-01/v1/mcp_trafico.jsonl`.

```bash
cd agentes
python analista_mcp.py 01 --variante v1           # reproduce las decisiones y la aprobación grabadas
python analista_mcp.py 01 --variante v1 --humano  # un integrante aprueba la escritura (s/n)
```

## Trayectoria (`trazas/consulta-01/v1/analista.jsonl`)

| Paso | Pensamiento (resumen) | Acción vía MCP | Observación real |
|------|-----------------------|----------------|------------------|
| 1 | Las tarifas de delivery son reglas estables: leerlas, no calcularlas | `leer_recurso(sancamilo://mercados/SAN_CAMILO)` | Cayma S/ 8; gratis desde S/ 150 |
| 2 | Buscar papa amarilla en el San Camilo | `buscar_producto("papa amarilla", mercado="San Camilo")` | **ERROR**: Mercado desconocido 'San Camilo'. Valores válidos: ALTIPLANO, RIO_SECO, SAN_CAMILO |
| 3 | Corregir: el mercado va con su código | `buscar_producto("papa amarilla", mercado="SAN_CAMILO")` | Solo el puesto 41, S/ 3.80, 40 kg (el puesto 27 está agotado y no aparece) |
| 4 | Buscar la palta | `buscar_producto("palta", "SAN_CAMILO")` | Puesto 12, palta fuerte S/ 9.00, 15 kg |
| 5 | Registrar el borrador; el celular va sin espacios, como dice la descripción | `registrar_pedido_borrador(...)` | **Aprobación humana: «s»** → `BORRADOR-01`, subtotal S/ 16.60 + envío S/ 8.00 = **S/ 24.60** |
| 6 | Responder | `final` | Resumen para el equipo |

- **Error corregido solo:** en el paso 2 el modelo escribió el nombre del mercado en lugar del código. El
  servidor no falló con una excepción: devolvió `isError: true` con los valores válidos, y el modelo se
  corrigió en el paso 3. Es exactamente para lo que sirve un mensaje de error que «explica cómo corregir».
- **Aprobación humana:** la política bloqueó la escritura hasta recibir «s» (ver `trazas/consulta-01/v1/consola.txt`).
  Sin aprobador, la misma política responde «registrar_pedido_borrador escribe y requiere aprobación humana».
- **Evidencia:** el borrador creado está en `trazas/consulta-01/v1/BORRADOR-01.json`; el resumen de la
  ejecución, en `resumen.json` (6 pasos, 1 error de herramienta, 0 bloqueos, catálogo de 4 526 caracteres).

## Las anotaciones son pistas, no garantías

`herramientas_de_escritura()` considera de escritura toda herramienta **sin** `readOnlyHint=true`. Si un
servidor ajeno marcara como «solo lectura» una herramienta que escribe, nuestra política le creería. Por eso
solo derivamos permisos de las anotaciones de **nuestro** servidor; un servidor de terceros se audita antes (E7)
y, si se conecta, sus herramientas se agregan a `requieren_aprobacion` a mano.
