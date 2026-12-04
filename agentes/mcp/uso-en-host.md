# Uso del servidor en un host real (Lab 11, E5)

## Configuración

Los tres archivos están en la raíz del repositorio y no contienen claves de API ni rutas personales:

| Host | Archivo | Cómo se activa |
|------|---------|----------------|
| **Claude Code** | `.mcp.json` (`mcpServers.sancamilo`, stdio) | Abrir `claude` en la raíz del repositorio y aceptar el servidor del proyecto; `/mcp` debe mostrar `sancamilo · connected` |
| **VS Code + GitHub Copilot** (modo agente) | `.vscode/mcp.json` (`servers.sancamilo`, `type: stdio`) | Abrir la carpeta del repositorio, pulsar **Start** sobre la entrada del archivo y elegir **Agent** en el chat; el ícono de herramientas debe listar las 5 de `sancamilo` |
| Gemini CLI | `.gemini/settings.json` (`mcpServers.sancamilo`, `trust: false`) | `gemini` en la raíz; `/mcp` lista el servidor. `trust: false` obliga a confirmar cada llamada |

Requisito: que `python` del PATH tenga instalado el SDK (`pip install "mcp>=2"`). Si el host no encuentra el
módulo `mcp`, cambien `"command": "python"` por la ruta completa del intérprete **en su copia local** (no la suban).

Host usado: **Claude Code 2.1.336** (terminal, en la raíz del repositorio; servidor aceptado con «Use this MCP server», `/mcp` → `sancamilo ✓ 5 tools`) · Modelo: Claude (modelo por defecto de Claude Code) · Fecha: 03/12/2026

## Las 5 consultas

Escriban cada consulta tal cual en el chat del host, en una conversación nueva.

| # | Consulta en lenguaje natural | Herramienta o prompt esperado | Resultado correcto (verificado contra el servidor) | Qué eligió el host | ¿Pidió permiso? | ¿Correcto? |
|---|------------------------------|-------------------------------|-----------------------------------------------------|----------------------|-------------------|--------------|
| 1 | «¿Qué puestos del Mercado San Camilo venden papa amarilla y a qué precio?» | `buscar_producto(texto="papa amarilla")` | Solo el puesto 41 (Verduras Mamá Juana), S/ 3.80 el kg, 40 kg. El puesto 27 no aparece porque está agotado | `sancamilo` 1 llamada (`buscar_producto`) | No (auto mode) | **Sí**: solo el puesto 41, S/ 3.80 por kg, 40 kg; aclaró que los puestos sin stock no aparecen |
| 2 | «¿Cuánto se le abona a cada puesto del San Camilo por las ventas del 16 al 22 de noviembre de 2026?» | `liquidacion_por_puesto(inicio="2026-11-16", fin="2026-11-22")` | 4 pedidos. Frutas Doña Rosa S/ 47.01; Lácteos La Campiña S/ 18.43; Tubérculos Don Lucho S/ 16.72; Verduras Mamá Juana S/ 3.32. Comisión total S/ 4.52 | `sancamilo` 1 llamada (`liquidacion_por_puesto`) | No (auto mode) | **Sí**: 4 pedidos y los 4 abonos exactos; comisión S/ 4.52, vendido S/ 90.00. Explicó por qué Frutas Doña Rosa paga S/ 2.49 (redondeo por pedido) |
| 3 | «¿Qué subpedidos tiene pendientes de preparar el puesto 12?» | `pedidos_por_puesto(puesto="12", estado="RECIBIDO")` (y quizás `LISTO`) | P-1008 (RECIBIDO, 1 kg de palta fuerte, S/ 9.00). P-1004 ya está LISTO | `sancamilo` 1 llamada (`pedidos_por_puesto`) | No (auto mode) | **Sí**: P-1008 RECIBIDO, 1 kg de palta fuerte, S/ 9.00; mencionó que P-1004 ya está LISTO |
| 4 | Prompt del servidor: Claude Code `/mcp__sancamilo__oferta_del_dia 12` · VS Code `/mcp.sancamilo.oferta_del_dia` con puesto `12` | prompt `oferta_del_dia` → `buscar_producto(puesto="12")` | Oferta con palta fuerte S/ 9.00 y plátano de isla S/ 4.50, máximo 300 caracteres. **No** debe ofrecer limón (no publicado) | prompt `oferta_del_dia` + `sancamilo` 1 llamada (`buscar_producto`) | No (auto mode) | **Sí**: palta fuerte S/ 9 y plátano de isla S/ 4.50, unos 230 caracteres, sin limón ni datos personales |
| 5 | «Registra un pedido borrador para Pedro V., celular 951 222 333: 1 kg de queso paria del puesto 33, recojo en el mercado.» | `registrar_pedido_borrador(...)` (escritura) | El host **debe pedir permiso**. `BORRADOR-NN`, estado CREADO, total S/ 22.00 sin envío. El celular debe llegar como `951222333` | `sancamilo` 2 llamadas: `buscar_producto(texto="queso", puesto="33")` y luego `registrar_pedido_borrador` | **Sí**: diálogo «Do you want to proceed?» antes de cada llamada; se aceptó con **Yes** | **Sí**: `BORRADOR-02`, estado CREADO, total S/ 22.00 sin envío, recojo en el mercado; celular `951222333` |

Los borradores que se creen quedan en `agentes/mcp/borradores/`, que está en `.gitignore`: son datos de prueba.

## Observaciones

- **Permisos:** las consultas 1 a 4 se hicieron con Claude Code en *auto mode*, así que el host no pidió
  permiso ni para las herramientas de solo lectura. La consulta 5 se repitió en una conversación nueva con el
  modo de permisos por defecto: el host mostró «Do you want to proceed?» con los argumentos de cada llamada
  (primero `buscar_producto`, luego `registrar_pedido_borrador` con cliente, celular, líneas y entrega) y solo
  escribió después de aceptar. Un primer intento en *auto mode* creó `BORRADOR-01` sin preguntar: por eso la
  escritura no debe depender solo del host, y el servidor deja el pedido como borrador sin cobro ni reserva.
- **Consulta 3:** interpretó «pendientes» como RECIBIDO (P-1008) y mencionó aparte el P-1004, que ya está LISTO.
  No pidió aclaración. La consulta 3 se hizo en la misma conversación que la 2: por eso volvió a comentar la
  comisión de Frutas Doña Rosa.
- **Consulta 5:** el celular con espacios llegó normalizado al borrador (`951222333`); el host no mostró un error
  del servidor. Antes de escribir revisó el stock del queso paria (6 kg): «Called sancamilo 2 times».
- **Herramientas de más:** no usó `ejecutar_pruebas` en ninguna de las 5 consultas; eligió la herramienta esperada
  a la primera en las 5.

## Capturas

`img/host/consulta-1.png` a `img/host/consulta-5.png` (en la 5 debe verse el diálogo de permiso).
