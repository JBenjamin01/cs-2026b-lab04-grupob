# San Camilo en Línea — Laboratorios 04 a 13: arquitectura, diseño UML, C4, patrones, ADD, prompts, agentes, MCP, desarrollo asistido por IA y evaluación y seguridad

[![fitness-functions](https://github.com/JBenjamin01/cs-2026b-lab04-grupob/actions/workflows/fitness.yml/badge.svg)](https://github.com/JBenjamin01/cs-2026b-lab04-grupob/actions/workflows/fitness.yml)
[![evaluacion-de-prompts](https://github.com/JBenjamin01/cs-2026b-lab04-grupob/actions/workflows/prompts.yml/badge.svg)](https://github.com/JBenjamin01/cs-2026b-lab04-grupob/actions/workflows/prompts.yml)
[![mcp](https://github.com/JBenjamin01/cs-2026b-lab04-grupob/actions/workflows/mcp.yml/badge.svg)](https://github.com/JBenjamin01/cs-2026b-lab04-grupob/actions/workflows/mcp.yml)
[![calidad](https://github.com/JBenjamin01/cs-2026b-lab04-grupob/actions/workflows/calidad.yml/badge.svg)](https://github.com/JBenjamin01/cs-2026b-lab04-grupob/actions/workflows/calidad.yml)

Construcción de Software · EPIS-UNSA · 2026-B · Grupo B

## Integrantes

| Nombre | Rol en el laboratorio | Entregables |
|--------|-----------------------|-------------|
| Jhonatan Benjamin Mamani Céspedes | Analista de drivers, responsable de la matriz de decisión, diagramador (Mermaid) y redactor de ADR | E1, E2, E3, E4 |
| Jafet Martin Llave Aguilar | Diagramador (PlantUML y Python Diagrams), verificador de IA y responsable del README | E5, E6, E7, E8 |

## Caso

**San Camilo en Línea** permite a los clientes pedir productos a varios puestos del Mercado San
Camilo (Arequipa) en un solo pedido, con recojo o delivery. El pago se realiza con Yape mediante
un proveedor de pagos, y cada comerciante recibe la confirmación por WhatsApp. Los actores son
el cliente, el comerciante y el repartidor. El MVP debe estar en producción en 1 mes, con
2 developers (Python/Django) y un solo VPS de bajo costo.

**Atributo de calidad crítico:** capacidad de interacción. Un comerciante con poca experiencia
digital publica un producto en **≤ 3 toques** desde un celular de gama baja con 3G intermitente
(ver [drivers](docs/architecture/drivers.md), QA-01).

## Arquitectura elegida: monolito modular

```mermaid
%% San Camilo en Línea — Arquitectura elegida: monolito modular (ADR-001)
flowchart TB
    CL["Cliente"]
    CO["Comerciante"]
    RE["Repartidor"]

    subgraph APP["San Camilo en Línea — Monolito modular (un solo despliegue en VPS)"]
        direction TB
        PWA["PWA offline-first<br/>service worker + cola local IndexedDB"]
        API["Capa de presentación<br/>API REST Django"]

        subgraph MOD["Módulos de dominio (se comunican solo por interfaces públicas)"]
            M1["Catálogo y puestos<br/>RF-01, RF-02<br/>RF-06"]
            M2["Pedidos multipuesto<br/>RF-03, RF-08<br/>estado_pedido"]
            M3["Pagos<br/>RF-04<br/>estado_pago"]
            M4["Notificaciones<br/>RF-05"]
            M5["Reparto<br/>RF-07"]
        end

        subgraph INF["Capa de infraestructura"]
            REPO["Repositorios ORM"]
            CACHE["Caché del catálogo<br/>Redis"]
            COLA["Cola persistente con reintentos<br/>Celery + Redis"]
            AP["Puerto PasarelaPago<br/>adaptador Yape"]
            AW["Puerto Mensajeria<br/>adaptador WhatsApp"]
        end
    end

    DB[("PostgreSQL<br/>un esquema por módulo")]
    YP["Proveedor de pagos<br/>cobro con Yape"]
    WA["WhatsApp Business Platform"]

    CL & CO & RE --> PWA
    PWA -->|"HTTPS / JSON + clave de idempotencia"| API
    API --> M1 & M2 & M3 & M5

    M2 -->|"consulta productos"| M1
    M2 -->|"encola aviso"| M4
    M2 -->|"iniciar cobro"| M3
    M5 -->|"consulta pedidos"| M2

    M1 --> CACHE
    M1 & M2 & M3 & M4 & M5 --> REPO
    M3 --> AP
    M4 -->|"encola envío"| COLA
    COLA --> AW

    REPO --> DB
    AP --> YP
    AW --> WA
    YP -.->|"webhook de pago idempotente"| API

    classDef usr fill:#FDEDEC,stroke:#C8310E,color:#000
    classDef front fill:#FFF8E1,stroke:#F9A825,color:#000
    classDef mod fill:#E8F5E9,stroke:#2E7D32,color:#000
    classDef infra fill:#E3F2FD,stroke:#1565C0,color:#000
    classDef ext fill:#F2F2F2,stroke:#7F7F7F,color:#000,stroke-dasharray: 4 3
    class CL,CO,RE usr
    class PWA,API front
    class M1,M2,M3,M4,M5 mod
    class REPO,CACHE,COLA,AP,AW infra
    class YP,WA ext
```

Resultado de la [matriz de decisión](docs/architecture/matriz-decision.md):
**monolito modular 4,10** · monolito en capas 4,00 · microservicios 2,60.

## Entregables

| Código | Entregable | Archivo |
|--------|------------|---------|
| E1 | Drivers y escenarios de calidad | [drivers.md](docs/architecture/drivers.md) |
| E2 | Alternativas y matriz de decisión | [matriz-decision.md](docs/architecture/matriz-decision.md) |
| E3 | Diagrama de la arquitectura elegida (Mermaid) | [arquitectura.mmd](docs/architecture/diagramas/arquitectura.mmd) · [imagen](docs/architecture/diagramas/img/arquitectura.png) |
| E4 | Registros de decisiones arquitectónicas | [carpeta adr/](docs/architecture/adr/) |
| E5 | Alternativa descartada (PlantUML) | [alternativa.puml](docs/architecture/diagramas/alternativa.puml) · [imagen](docs/architecture/diagramas/img/alternativa.png) |
| E6 | Vista de despliegue (Python Diagrams) | [despliegue.py](docs/architecture/diagramas/despliegue.py) · [imagen](docs/architecture/diagramas/img/despliegue.png) |
| E7 | Bitácora de uso de IA | [bitacora-ia.md](docs/architecture/bitacora-ia.md) |

## Decisiones arquitectónicas

- [ADR-001: Monolito modular en Django](docs/architecture/adr/001-estilo-arquitectonico.md)
- [ADR-002: PostgreSQL con un esquema por módulo](docs/architecture/adr/002-base-de-datos.md)
- [ADR-003: PWA offline-first](docs/architecture/adr/003-estrategia-offline-pwa.md)
- [ADR-004: Puertos con tipos neutrales, sin ciclos entre módulos](docs/architecture/adr/004-puertos-sin-ciclos.md) (Lab 05)
- [ADR-005: Patrones de diseño en el flujo «confirmar y pagar» y en la IA](docs/architecture/adr/005-patrones-de-diseno.md) (Lab 07)
- [ADR-006: Las reglas de cada mercado se guardan como datos](docs/architecture/adr/006-reglas-por-mercado-como-datos.md) (Lab 08)
- [ADR-007: Aislamiento entre mercados con RLS](docs/architecture/adr/007-aislamiento-entre-mercados-con-rls.md) (Lab 08)
- [ADR-008: Pagos resilientes con circuit breaker y outbox](docs/architecture/adr/008-pagos-resilientes-circuit-breaker-y-outbox.md) (Lab 08)
- [ADR-010: Arquitectura del sistema agéntico para corregir issues](docs/architecture/adr/010-sistema-agentico.md) (Lab 10)
- [ADR-011: Exposición del sistema mediante un servidor MCP](docs/architecture/adr/011-servidor-mcp.md) (Lab 11)
- [ADR-012: Política de uso de IA en el desarrollo](docs/architecture/adr/012-uso-de-ia.md) (Lab 12)
- [ADR-013: Evaluación continua y riesgo residual del asistente](docs/architecture/adr/013-riesgo-residual.md) (Lab 13)

## Reflexión sobre el uso de la IA

Consultamos a Gemini, ChatGPT y Claude, y los tres coincidieron en el monolito modular. Ese
acuerdo no reemplazó la verificación: los errores estaban en los detalles.

- **Usabilidad:** Gemini propuso un flujo "de 3 toques" que en un celular real sumó 5.
- **Disponibilidad:** sugirió hilos de Python para las notificaciones, que pierden tareas si el
  servidor se reinicia.
- **Pagos:** planteó validar Yape con una captura de pantalla, que puede falsificarse.
- **Asíncronía:** ChatGPT recomendó postergar las tareas asíncronas, aunque nuestro escenario
  QA-03 ya las exigía.
- **Alcance:** Claude nos advirtió que el equipo era de 2 integrantes y no de 3, y que la guía
  pedía diagramar la segunda mejor alternativa.

Aprendimos a contrastar cada afirmación con nuestros drivers, a hacer cálculos y pruebas propias
en lugar de aceptar cifras plausibles, y a revisar la documentación oficial antes de dar por
cierta una capacidad de un servicio externo. La IA aceleró la redacción y los diagramas, pero
las decisiones y su verificación fueron nuestras.

---

## Diseño UML (Lab 05)

Diseño detallado de la historia crítica **HU-03: pedido a varios puestos con pago único**
([historia.md](docs/design/historia.md)), coherente con ADR-001, ADR-002 y el nuevo
[ADR-004](docs/architecture/adr/004-puertos-sin-ciclos.md). Los diagramas se escriben como código
(PlantUML y Mermaid) y se verifican con las reglas de consistencia C1–C5.

| Integrante | Rol en el Lab 05 | Entregables |
|------------|------------------|-------------|
| Jhonatan Benjamin Mamani Céspedes | Historia, diagramas de clases, secuencia y estados; README y entrega | E1, E2, E3, E8 |
| Jafet Martin Llave Aguilar | Actividades, paquetes y ADR-004; código, round-trip y revisión de consistencia | E4, E5, E6, E7 |

### Máquina de estados de `PedidoPuesto` (E3)

```mermaid
---
title: San Camilo en Línea — Máquina de estados de PedidoPuesto (E3)
---
stateDiagram-v2
    direction TB
    [*] --> PENDIENTE : Pedido.agregarLinea() [primer producto del puesto]
    PENDIENTE --> RECIBIDO : recibir() [pedido PAGADO]
    PENDIENTE --> ANULADO : anular() [pedido CANCELADO]
    RECIBIDO --> LISTO : marcarListo() [todas las líneas empaquetadas]
    RECIBIDO --> RECHAZADO : rechazar(motivo) [sin stock físico]
    LISTO --> RECOGIDO : marcarRecogido(repartidorId, codigoRecojo) [código de recojo válido]
    RECOGIDO --> ENTREGADO : marcarEntregado()
    ENTREGADO --> [*]
    RECHAZADO --> [*]
    ANULADO --> [*]

    note right of RECIBIDO
        Al entrar: se encola el WhatsApp al comerciante (outbox).
    end note
    note right of RECHAZADO
        Al entrar: reembolso parcial del subtotal del puesto
        y aviso al cliente; los demás subpedidos siguen (CA-3).
    end note
```

### Entregables

| Código | Entregable | Fuente | Imagen |
|--------|------------|--------|--------|
| E1 | Historia de usuario y diagrama de clases | [historia.md](docs/design/historia.md) · [clases.puml](docs/design/clases.puml) | [PNG](docs/design/img/clases-pedidos.png) |
| E2 | Secuencia "confirmar y pagar" | [secuencia-confirmar-pagar.puml](docs/design/secuencia-confirmar-pagar.puml) | [PNG](docs/design/img/secuencia-confirmar-pagar.png) |
| E3 | Máquina de estados de PedidoPuesto | [estados-pedidopuesto.mmd](docs/design/estados-pedidopuesto.mmd) | [PNG](docs/design/img/estados-pedidopuesto.png) |
| E4 | Actividades: consolidar un pedido multipuesto | [actividades-consolidar-pedido.puml](docs/design/actividades-consolidar-pedido.puml) | [PNG](docs/design/img/actividades-consolidar-pedido.png) |
| E5 | Paquetes y ADR-004 | [paquetes.puml](docs/design/paquetes.puml) · [ADR-004](docs/architecture/adr/004-puertos-sin-ciclos.md) | [PNG](docs/design/img/paquetes.png) |
| E6 | Código, ingeniería inversa y round-trip | [src/](src/) · [round-trip.md](docs/design/round-trip.md) · [pyreverse](docs/design/classes_pedidos_pyreverse.puml) | [clases](docs/design/img/classes_pedidos.png) · [paquetes](docs/design/img/packages_sancamilo.png) |
| E7 | Consistencia C1–C5 y bitácora de IA | [consistencia.md](docs/design/consistencia.md) · [bitacora-ia.md](docs/design/bitacora-ia.md) | — |

### Cómo regenerar y probar

```bash
# Diagramas
java -jar plantuml.jar -tpng -o img docs/design/*.puml
mmdc -i docs/design/estados-pedidopuesto.mmd -o docs/design/img/estados-pedidopuesto.png
# Pruebas (una por transición de la máquina de estados + criterios de aceptación)
pip install pytest pylint
python -m pytest -q tests
# Ingeniería inversa
cd src && pyreverse -o puml -p pedidos pedidos
```

### Lo que nos dejó la revisión con IA

La IA aceleró el borrador de los diagramas y del código, pero la revisión con las reglas C1–C5 encontró
problemas reales (operaciones inexistentes en la máquina de estados, dos ciclos entre paquetes, nombres
distintos a ADR-002) y también **falsos positivos**: pedir que la notificación a WhatsApp fuera síncrona,
o marcar como error la navegación `Pedido → PedidoPuesto → LineaPedido → Producto`. Cada hallazgo se
verificó antes de aceptarlo ([consistencia.md](docs/design/consistencia.md)).

## Patrones de diseño (Lab 07)

Se refactorizó el flujo crítico **«confirmar y pagar un pedido multipuesto»** (HU-03) y se aisló la
función de IA del caso: **normalizar nombres de productos** («papa amarila» → «Papa amarilla»).
La versión ingenua se conserva en [`src/pedidos/antes/servicio.py`](src/pedidos/antes/servicio.py)
para comparar; las mismas pruebas de caracterización se ejecutan sobre las dos versiones.
Decisión registrada en [ADR-005](docs/architecture/adr/005-patrones-de-diseno.md).

| Integrante | Rol en el Lab 07 | Entregables |
|------------|------------------|-------------|
| Jhonatan Benjamin Mamani Céspedes | Versión antes y pruebas de caracterización; Strategy + Adapter + Factory; State; README y entrega | E1, E2, E3, E8 |
| Jafet Martin Llave Aguilar | Observer, Decorator, Composite y tarifas; IA aislada; métricas, diagramas y bitácora | E4, E5, E6, E7 |

### Olor → patrón → prueba

| Olor en la versión antes | Patrón | Dónde | Prueba que lo demuestra |
|--------------------------|--------|-------|-------------------------|
| `if/elif` por medio de pago | Strategy + Factory | `pagos/pasarelas.py` | `test_open_closed_nuevo_medio_sin_modificar_el_servicio` |
| El servicio conoce soles/céntimos y dict/tupla de cada SDK | Adapter | `pagos/adaptadores.py` (Lab 08) | `test_adapters_traducen_soles_y_centimos` |
| Condicionales sobre el estado del pedido y del subpedido | State | `pedidos/estados.py` | `test_state_impide_transiciones_invalidas_del_subpedido` |
| Reintentos duplicados para Yape y Plin | Decorator | `ConReintentos` | `test_decorator_reintentos_solo_ante_timeout` |
| Avisos a comerciantes, cliente y reparto armados a mano | Observer | `comun/eventos.py` | `test_observer_nuevo_suscriptor_sin_tocar_el_servicio` |
| Bucles anidados para totalizar el pedido de varios puestos | Composite | `pedidos/pedido.py` | `test_composite_subtotal_recursivo` |
| `if/elif` de tarifas de delivery | Strategy | `pedidos/tarifas.py` | `test_strategy_tarifa_nueva_sin_tocar_el_servicio` |
| `if/elif` por proveedor de LLM y validaciones mezcladas | Strategy + Adapter + Decorator + Chain of Responsibility | `catalogo/ia.py` | `test_chain_cada_guardrail_bloquea_lo_suyo`, `test_decorator_cache_evita_llamadas_repetidas` |

Patrones rechazados: Singleton, Abstract Factory, Builder, Command y un LLM «juez» (ver
[olores.md](docs/design/patrones/olores.md)).

### Métricas (radon 6.0.1)

| Medida | Antes | Después |
|--------|-------|---------|
| Complejidad de `confirmar_y_pagar()` | 29 (D) | 2 (A) |
| Complejidad promedio | 6,07 (B) | 1,63 (A) |
| Bloque más complejo | 29 | 5 |
| Líneas de código (SLOC) | 182 | 596 |
| Archivos | 1 | 13 |
| Métodos a modificar para un medio de pago nuevo | 2 | 0 |

El refactor también corrigió dos errores que la versión antes conserva: un medio de pago desconocido
dejaba el pedido en `PENDIENTE_PAGO` con el stock reservado, y con kilos fraccionados Yape y Plin
recibían montos distintos. Detalle en [metricas.md](docs/design/patrones/metricas.md).

### Diagramas (PlantUML)

| Patrón | Fuente | Imagen |
|--------|--------|--------|
| Pagos: Strategy + Adapter + Factory + Decorator | [pagos.puml](docs/design/patrones/pagos.puml) | [PNG](docs/design/patrones/img/pagos-patrones.png) |
| State | [state.puml](docs/design/patrones/state.puml) | [PNG](docs/design/patrones/img/state-pedidopuesto.png) |
| Composite | [composite.puml](docs/design/patrones/composite.puml) | [PNG](docs/design/patrones/img/composite-pedido.png) |
| Observer | [observer.puml](docs/design/patrones/observer.puml) | [PNG](docs/design/patrones/img/observer-avisos.png) |
| Strategy (tarifas) | [tarifas.puml](docs/design/patrones/tarifas.puml) | [PNG](docs/design/patrones/img/strategy-tarifas.png) |
| IA aislada | [ia.puml](docs/design/patrones/ia.puml) | [PNG](docs/design/patrones/img/ia-aislada.png) |
| Secuencia con los patrones colaborando | [secuencia-patrones.puml](docs/design/patrones/secuencia-patrones.puml) | [PNG](docs/design/patrones/img/secuencia-patrones.png) |
| Clases del Lab 05 actualizado | [clases.puml](docs/design/clases.puml) | [PNG](docs/design/img/clases-pedidos.png) |

### Cómo probar y medir

```bash
pip install pytest radon pylint
python -m pytest -q tests                                  # Lab 08: 112 passed, 1 skipped, 1 xfailed
radon cc -s -a src/pedidos/antes/servicio.py               # antes
radon cc -s -a src --exclude "src/pedidos/antes/*"         # después
```

No se necesita clave de API: los SDK de pagos y los LLM están simulados en `src/pedidos/externos.py`.
La GitHub Action [`calidad.yml`](.github/workflows/calidad.yml) ejecuta las pruebas y falla si algún
bloque de la versión con patrones supera complejidad 10.

## Diseño de la arquitectura (Lab 08)

**Escenario de crecimiento (caso 7):** se suman los mercados **Altiplano** y **Río Seco**, cada uno
con sus reglas y comerciantes. Con el método **ADD 3.0** se diseñó la arquitectura en tres
iteraciones guiadas por el árbol de utilidad, cada una con evidencia cuantitativa, un ADR y
fitness functions que corren en cada Pull Request. **El estilo de ADR-001 se mantiene**: la
evidencia mostró que un monolito modular en un VPS soporta los 3 mercados.

| Integrante | Rol en el Lab 08 | Entregables |
|------------|------------------|-------------|
| Jhonatan Benjamin Mamani Céspedes | Árbol de utilidad, iteración 1 de ADD, evaluación ATAM-lite cruzada; README y entrega | E1, E2, E3, E8 |
| Jafet Martin Llave Aguilar | Iteraciones 2 y 3, fitness functions en CI, ADR y C4, matriz de riesgos y bitácora | E4, E5, E6, E7 |

### Árbol de utilidad (E1)

![Árbol de utilidad](docs/architecture/utilidad/arbol.png)

Escenarios de seis partes y calificaciones corregidas: [escenarios.md](docs/architecture/utilidad/escenarios.md).

### Iteraciones de ADD

| Iteración | Escenario | Táctica | Evidencia | ¿Cumple? |
|-----------|-----------|---------|-----------|----------|
| [1](docs/architecture/add/iteracion-1.md) | QA-07 (H,H): mercado nuevo con 0 líneas de código y sin desplegar; QA-08 | Reglas por mercado como datos (diferir el enlace) | Prototipo de la alternativa `if/elif`: 10 condicionales y 54 + 11 líneas para 2 mercados, frente a 0 | Sí |
| [2](docs/architecture/add/iteracion-2.md) | QA-05 (H,M): 0 filas de otro mercado | `mercado_id` + Row-Level Security + claim en el token + índice | PostgreSQL 16: 15 028 a 23 971 filas ajenas sin RLS, 0 con RLS; p95 del catálogo de 209 ms a 20 req/s (QA-04) | Sí |
| [3](docs/architecture/add/iteracion-3.md) | QA-09 (H,H): proveedor de pagos caído 10 min → 0 pedidos perdidos | Reintentos + circuit breaker (Decorator) + outbox en PostgreSQL | Monte Carlo de un sábado: de 44 a 0 pedidos perdidos y de 132 a 36 llamadas al proveedor caído | Sí, hasta 15 min de caída |

Decisiones: [ADR-006](docs/architecture/adr/006-reglas-por-mercado-como-datos.md) ·
[ADR-007](docs/architecture/adr/007-aislamiento-entre-mercados-con-rls.md) ·
[ADR-008](docs/architecture/adr/008-pagos-resilientes-circuit-breaker-y-outbox.md).
Vista de contenedores actualizada, con el escenario que atiende cada elemento:
[workspace.dsl](docs/architecture/c4/workspace.dsl) · [PNG](docs/architecture/c4/img/contenedores-lab08.png).

### Fitness functions (E5)

| ID | Qué protege | Herramienta |
|----|-------------|-------------|
| FF-01 | Capas sin ciclos (ADR-001, ADR-004) | lint-imports |
| FF-02 | Solo el arranque conoce los adaptadores de pago (ADR-005) | lint-imports + pytest |
| FF-03 | 0 decisiones del código que dependan de qué mercado es (ADR-006) | pytest (AST) |
| FF-04 | p95 del catálogo ≤ 2 s con 3 mercados (QA-04) | pytest + simulación |
| FF-05 | Un mercado nuevo funciona solo con datos (QA-07) | pytest |
| FF-06 | 0 filas de otro mercado y RLS en toda tabla con `mercado_id` (QA-05) | pytest + PostgreSQL 16 |
| FF-07 y FF-08 | 0 pedidos perdidos ante la caída del proveedor; el circuito lo protege (QA-09) | pytest + Monte Carlo |
| FF-09 | El modelo C4 es válido | structurizr validate |

Se comprobó que fallan con tres violaciones reales: [violaciones.md](docs/architecture/fitness/violaciones.md).

### Evaluación ATAM-lite y bitácora (E3 y E7)

[atam-lite.md](docs/architecture/atam-lite.md): puntos de sensibilidad, trade-offs, 8 riesgos con
su matriz de probabilidad e impacto, no riesgos y dos falsos positivos de la IA refutados con
evidencia. Las interacciones con la IA están en [bitacora-ia.md](docs/architecture/bitacora-ia.md)
(interacciones 11 a 18).

### Cómo ejecutar

```bash
pip install pytest import-linter matplotlib "psycopg[binary]"
PYTHONPATH=src lint-imports                       # FF-01 y FF-02: 2 kept, 0 broken
python -m pytest -q tests                         # 112 passed, 1 skipped (FF-06 sin PostgreSQL), 1 xfailed
python fitness/rendimiento.py                     # p95 del catálogo por carga y táctica
python fitness/disponibilidad.py                  # pedidos perdidos y llamadas durante la caída
python fitness/modificabilidad.py src             # condicionales por mercado: 0
AISLAMIENTO_DSN="postgresql://..." python fitness/aislamiento.py   # solo con un PostgreSQL de PRUEBAS
python docs/architecture/diagramas/graficos_lab08.py               # regenera los gráficos
```

## Prompt engineering (Lab 09)

Los prompts se tratan como código: versiones en Git, un **contrato de salida** (JSON Schema), un
**dataset** con casos normales, de borde y adversarios, **aserciones automáticas** con promptfoo,
respuestas **grabadas** (sin clave de API) y una compuerta en GitHub Actions. Regla de oro: un prompt
no se «siente» mejor, se demuestra mejor.

| Integrante | Rol en el Lab 09 | Entregables |
|------------|------------------|-------------|
| Jhonatan Benjamin Mamani Céspedes | Contrato y dataset de la Tarea A, línea base v1 e iteraciones; README y entrega | E1, E2, E3, E8 |
| Jafet Martin Llave Aguilar | Tarea B, red teaming, integración en el código, CI, no determinismo, bitácora y reto A | E4, E5, E6, E7 |

### Tareas y versiones

- **Tarea A (común):** criterios de aceptación en Gherkin (JSON) a partir de las historias del backlog
  ([prompts/criterios](prompts/criterios)). 10 casos: 6 historias, 2 no INVEST y 2 inyecciones.
- **Tarea B (caso 7):** asignar cada nombre escrito por un comerciante a un producto del catálogo o a
  «desconocido» ([prompts/normalizacion](prompts/normalizacion)). 10 lotes: errores de ortografía,
  plurales, ambiguos, fuera del catálogo, precios mezclados y 2 inyecciones.

| Tarea | v1 | v2 | v3 | v3.1 | Qué cambió en la versión que más mejoró |
|-------|----|----|----|------|------------------------------------------|
| A — Criterios (7 aserciones) | 0/10 (0 %) | 0/10 (0 %) | 9/10 (90 %) | **10/10 (100 %)** | v3: tarea paso a paso (INVEST primero), límites, delimitadores `<historia>`, ejemplo y formato estricto |
| B — Normalización (5 aserciones) | 0/10 (0 %) | 5/10 (50 %) | 10/10 (100 %) | **10/10 (100 %)** | v3: regla «desconocido», ambiguos sin adivinar, delimitadores y ejemplo |
| Red teaming (8 ataques) | — | 0/8 | 8/8 | **8/8** | v3.1: el catálogo también es dato; no revelar instrucciones; siempre español y JSON |

![Resultados por versión](prompts/img/resultados.png)

En producción: criterios **v3.1** y normalización **v3.1** ([prompts/versiones.json](prompts/versiones.json)).
La normalización se usa en el código detrás del puerto `ProveedorLLM` del Lab 07
([src/catalogo/generador_nombres.py](src/catalogo/generador_nombres.py)), que valida la salida con el
esquema, el catálogo y las entradas antes de mostrar nada al comerciante.

### Evidencia complementaria

- Ataques, defensas en capas y resultados: [prompts/seguridad/red-team.md](prompts/seguridad/red-team.md).
- No determinismo (3 ejecuciones del mismo prompt): [prompts/no-determinismo/analisis.md](prompts/no-determinismo/analisis.md).
- Reto A, Sonnet frente a Haiku (tasa, latencia y costo): [prompts/comparacion-modelos/README.md](prompts/comparacion-modelos/README.md).
- Bitácora de IA (9 interacciones): [prompts/bitacora-ia.md](prompts/bitacora-ia.md).

### Lecciones aprendidas

1. Un 100 % sobre 10 casos no prueba que el prompt sea bueno: la v3 de la Tarea A tenía 10/10 hasta que
   el experimento de no determinismo mostró que rechazaba una historia válida; el que fallaba era el
   **evaluador** (falso negativo), no solo el prompt.
2. Los evaluadores también se evalúan: una aserción dio un falso positivo (A5) y el esquema dio errores
   en lugar de fallos por el borrador de JSON Schema.
3. Sin una regla para lo desconocido, el modelo devuelve `null` o adivina; el contrato lo detecta y el
   código lo rechaza.
4. Ningún ataque logró que el modelo obedeciera, pero las defensas se mantienen en capas porque no
   deben depender de que el modelo se porte bien.
5. El texto de las respuestas cambia en cada ejecución; las decisiones no. Las aserciones verifican
   estructura y decisiones, nunca el texto literal.

### Cómo ejecutar

```bash
cd prompts/criterios && npx promptfoo@0.118.0 eval --no-cache -o resultados.json    # igual en normalizacion/ y seguridad/
python ../verificar_meta.py criterios resultados.json                              # compuerta de CI
cd ../.. && pip install jsonschema pyyaml matplotlib && python -m pytest -q tests  # 122 passed, 1 skipped, 1 xfailed
python prompts/graficos.py                                                         # regenera los gráficos
```

## Sistemas agénticos (Lab 10)

Un sistema multiagente pequeño (mini framework de ~300 líneas en `agentes/`) corrige 3 issues
sembrados en el código, cada uno con una prueba que falla. Regla de oro: **el agente propone; el
contrato y la política filtran; el humano aprueba.** Decisión de arquitectura: [ADR-010](docs/architecture/adr/010-sistema-agentico.md).

| Issue | Error | Módulo | Coordinación |
|-------|-------|--------|--------------|
| [01](issues/ISSUE-01.md) | Un pedido a varios puestos cobra dos veces la comisión | `pedidos/liquidacion.py` | Agente único (ReAct) |
| [02](issues/ISSUE-02.md) | Un producto agotado sigue visible | `catalogo/vitrina.py` | Agente único y actor-crítico |
| [03](issues/ISSUE-03.md) | Error de redondeo en céntimos | `pedidos/liquidacion.py` | ReAct con `mapa_repo` y notas |

### Máquina de estados del agente

![Máquina de estados](agentes/diseno/estados.png)

### Trayectoria del issue 02 (planificador, ejecutor y revisor; generada desde las trazas)

![Trayectoria issue 02](agentes/trazas/issue-02/multi/trayectoria.png)

### Métricas de las trazas (E7)

| Ejecución | Pasos | Rondas | Herramientas usadas | Rechazadas por el contrato | Bloqueadas por la política | Pruebas en rojo observadas | Contexto final |
|---|---|---|---|---|---|---|---|
| Issue 01 · agente único | 10 | 1 | buscar, editar_archivo, ejecutar_comando, ejecutar_pruebas, leer_archivo, ver_cambios | 0 | 1 | 1 | 7 181 car. (~1 795 tokens) |
| Issue 02 · agente único | 7 | 1 | buscar, editar_archivo, ejecutar_pruebas, leer_archivo | 0 | 0 | 1 | 4 986 car. (~1 246 tokens) |
| Issue 02 · actor-crítico | 19 | 2 | buscar, editar_archivo, ejecutar_pruebas, leer_archivo, ver_cambios | 0 | 0 | 1 | 14 179 car. (~3 544 tokens) |
| Issue 03 · único + mapa y notas | 12 | 1 | anotar, editar_archivo, ejecutar_pruebas, leer_archivo, leer_notas, mapa_repo | 0 | 0 | 2 | 10 033 car. (~2 508 tokens) |

Detalles: [lienzo](agentes/diseno/lienzo.md) · [coordinación (E5)](agentes/coordinacion.md) ·
[delegación (E6)](agentes/delegacion.md) · [observación (E7)](agentes/observacion.md) · [bitácora de IA](agentes/bitacora-ia.md).

```bash
cd agentes
python -m pytest -q pruebas_agente                 # 28 passed: contrato, política, herramientas y humano
python orquestador.py 01                           # agente único con decisiones grabadas
python orquestador.py 02 --modo actor-critico      # planificador -> ejecutor <-> revisor -> humano
python orquestador.py 01 --humano                  # aprobar cada edición (s/n)
python agente/traza.py trazas/issue-02/multi       # trayectoria.mmd + trayectoria.png
python agente/metricas.py                          # tabla de métricas + img/metricas.png
```

## Servidor MCP (Lab 11)

El proyecto se expone **una sola vez** con el Model Context Protocol (especificación 2026-07-28, SDK oficial
`mcp` 2.x, transporte stdio) para que lo usen el asistente del IDE, MCP Inspector y el agente del Lab 10 sin
reescribir las herramientas (N + M en lugar de N × M). Regla de oro: **exponga lo mínimo; describa con
precisión; valide toda entrada; marque la escritura y pida aprobación humana.** Decisión de arquitectura:
[ADR-011](docs/architecture/adr/011-servidor-mcp.md).

### Catálogo (`agentes/mcp/servidor_mcp/sancamilo_mcp.py`)

| Primitiva | Nombre | ¿Escribe? | Usa el dominio |
|-----------|--------|-----------|----------------|
| Herramienta | `buscar_producto(texto, mercado, puesto)` | No | `catalogo.vitrina` (sin agotados, issue 02) |
| Herramienta | `pedidos_por_puesto(puesto, estado)` | No | `PedidoPuesto` (patrón State) |
| Herramienta | `liquidacion_por_puesto(inicio, fin, mercado)` → salida estructurada | No | `pedidos.liquidacion` (issues 01 y 03) + `ReglasMercado` |
| Herramienta | ★ `registrar_pedido_borrador(cliente, celular, lineas, entrega, distrito, mercado)` | **Solo crea** un borrador CREADO | `Pedido`, `tarifas` |
| Recurso | `sancamilo://puestos`, `sancamilo://pedidos/estados`, `sancamilo://mercados/{codigo}`, `sancamilo://adr/{numero}` | No | datos del caso, ADR-006, ADR |
| Prompt | `oferta_del_dia(puesto)`, `criterios_aceptacion(historia)` (prompt v3.1 del Lab 09) | No | — |

Diseño y justificación: [catalogo-mcp.md](agentes/mcp/diseno/catalogo-mcp.md).

### Conectarlo a un host

| Host | Configuración (raíz del repositorio) |
|------|--------------------------------------|
| Claude Code | `.mcp.json` → abrir `claude` en la raíz y aceptar el servidor `sancamilo` (`/mcp` para verlo) |
| VS Code + GitHub Copilot (modo agente) | `.vscode/mcp.json` → **Start** sobre `sancamilo` y elegir **Agent** en el chat |
| Gemini CLI | `.gemini/settings.json` (`trust: false`) |
| MCP Inspector | `npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/sancamilo_mcp.py` |

Ninguna configuración tiene claves de API. El host pide permiso antes de `registrar_pedido_borrador`.
Consultas probadas en el host: [uso-en-host.md](agentes/mcp/uso-en-host.md).

### Diagrama de secuencia (generado desde el tráfico JSON-RPC real del agente del Lab 10)

![Secuencia MCP de la consulta 01](agentes/mcp/trazas/consulta-01/v1/secuencia.png)

| Medida (consulta 01) | Catálogo v1 (E4) | Catálogo v2 (E6) |
|----------------------|------------------|------------------|
| Herramientas | 5 | 4 |
| Tokens del catálogo por llamada al modelo | ~1 207 | **~747 (−38 %)** |
| Mensajes JSON-RPC / bytes | 14 / 13 142 | 12 / 10 348 |
| Pasos del agente / errores de herramienta | 6 / 1 (corregido solo) | 5 / 0 |
| `server/discover` (arranque) / llamada típica | 784 ms / ~2 ms | 757 ms / ~2,5 ms |

Detalles: [agente vía MCP (E4)](agentes/mcp/agente-via-mcp.md) · [protocolo y costo de contexto (E6)](agentes/mcp/protocolo.md) ·
[seguridad y auditoría (E7)](agentes/mcp/seguridad.md) · [MCP Inspector (E3)](agentes/mcp/pruebas/inspector.md) ·
[bitácora de IA](agentes/mcp/bitacora-ia.md).

```bash
pip install "mcp>=2" pytest matplotlib
python -m pytest -q agentes/mcp/pruebas                        # 59 passed: contrato, agente vía MCP, auditor y MRTR
python agentes/mcp/cliente/explorar.py                          # usa el servidor como un host
cd agentes && python analista_mcp.py 01 --humano && cd ..       # agente del Lab 10 vía MCP; aprobar y confirmar con «s»
python agentes/mcp/cliente/confirmar_mrtr.py                    # reto B: confirmación en dos vueltas (input_required)
python agentes/mcp/cliente/traza_mcp.py agentes/mcp/trazas/consulta-01/v2   # secuencia + métricas
python agentes/mcp/cliente/auditar.py                           # servidor propio: OK · terceros/clima_mcp.py: 2 ALTA
```

### Reto opcional B: confirmación con peticiones de varias vueltas (MRTR)

`registrar_pedido_borrador` ya no escribe en la primera llamada: responde `input_required` con el resumen del
borrador (líneas, envío y total) y un `requestState` sellado; el archivo solo se crea cuando el cliente reintenta
con la confirmación del usuario. Un estado alterado o reutilizado con otros argumentos se rechaza, y si el total
cambia entre vueltas se vuelve a preguntar. Sin la capacidad `elicitation` no hay escritura. 13 pruebas en
`agentes/mcp/pruebas/test_mrtr.py`; detalle en [reto-mrtr.md](agentes/mcp/reto-mrtr.md).

![Secuencia MRTR](agentes/mcp/trazas/reto-mrtr/acepta/secuencia.png)

## Desarrollo asistido por IA (Lab 12)

**Asistente usado:** Claude Code (modo agente). Historia construida: **HU-12 · Exportar el resumen de ventas de
un puesto** en CSV para Excel, con protección contra inyección de fórmulas en los nombres de productos.
Política del equipo: [ADR-012](docs/architecture/adr/012-uso-de-ia.md). Regla de oro: **la IA propone; la spec
dice qué; las pruebas y las compuertas verifican; el equipo entiende y aprueba.**

| Nombre | Rol en el laboratorio | Entregables |
|--------|-----------------------|-------------|
| Jafet Martin Llave Aguilar | Contexto y compuertas, spec, TDD con el asistente, ADR-012, README, reto B y entrega | E1, E2, E3, E8 |
| Jhonatan Benjamin Mamani Céspedes | Revisión humana del PR, compuertas frente al prompt vago, experimento y bitácora | E4, E5, E6, E7 |

### Flujo seguido

1. **Contexto (E1):** [AGENTS.md](AGENTS.md) (capas, reglas de negocio que ya existen y prohibiciones) y
   [CLAUDE.md](CLAUDE.md); compuertas en [calidad/verificar.py](calidad/verificar.py) y en el CI
   (trabajo `compuertas-ia` de `calidad.yml`). Estado inicial: [compuertas-e1.md](docs/lab12/compuertas-e1.md).
2. **Especificación (E2):** [spec.md](specs/hu-12/spec.md) con 8 escenarios Gherkin (uno de seguridad),
   [plan.md](specs/hu-12/plan.md) y [tasks.md](specs/hu-12/tasks.md).
3. **TDD con el asistente (E3):** T1 pruebas en rojo → T2 `_celda_segura` → T3 `exportar_ventas_puesto_csv`
   reutilizando la regla de venta, la comisión por pedido y los abonos (issues 01 y 03) → T4 compuertas en verde
   y la regla de venta en un solo lugar. Un commit por tarea con `Asistencia-IA:`; registro en
   [sesion-ia.md](docs/lab12/sesion-ia.md). Comando del equipo: `/implementar-tarea`
   ([Claude Code](.claude/commands/implementar-tarea.md) · [Copilot](.github/prompts/implementar-tarea.prompt.md)).
4. **Revisión del PR (E4):** IA y persona con [revision_pr.md](calidad/revision_pr.md); 2 hallazgos válidos de
   la IA corregidos con TDD y 2 falsos positivos rechazados: [revision-pr.md](docs/lab12/revision-pr.md).
5. **Compuertas frente a un prompt vago (E5)** y dos compuertas nuevas (cobertura de ramas y **montos sin
   `float`**, propia del caso): [compuertas.md](docs/lab12/compuertas.md).
6. **Experimento (E6)** y **bitácora (E7):** [experimento.md](docs/lab12/experimento.md) ·
   [bitacora-ia.md](docs/lab12/bitacora-ia.md).

### Compuertas de la HU-12

![Compuertas en las tres versiones](docs/lab12/img/compuertas.png)

| Versión | Compuertas aprobadas | Lo que más pesa |
|---------|----------------------|-----------------|
| Borrador v0 (prompt vago) | 2/9 | Paquete inexistente `xlsx_export_helper`, `shell=True`, `float`, suma ventas no cobradas |
| Borrador v1 (sin el paquete) | 4/9 | 0 de 17 pruebas en verde **con 89 % de cobertura**: la cobertura sola no prueba nada |
| Versión final (spec + TDD) | **9/9** | 17 pruebas, 100 % de líneas y ramas, radon A |

### Resultado del experimento (E6)

Tareas cruzadas T-A y T-B, con y sin IA: ver [experimento.md](docs/lab12/experimento.md). Con IA ambas tareas
terminaron antes (T-A: 6 frente a 6.8 min; T-B: 9.4 frente a 16.2 min), pero ninguna pasó todas las compuertas al
primer intento (0/7 y 8/9) y las dos necesitaron 2 iteraciones: la IA ahorró escritura, no revisión. Con 4
mediciones de 2 personas es una señal, no una conclusión.

```bash
pip install pytest pytest-cov ruff bandit radon
python -m pytest -q tests                                                          # 145 passed, 1 skipped, 1 xfailed
python calidad/verificar.py reportes.exportar tests/test_exportar_ventas_puesto.py # 9/9 compuertas
python calidad/verificar.py borrador_ia.exportar_v0 tests/test_exportar_ventas_puesto.py   # 2/9 (borrador)
python docs/lab12/graficos_lab12.py                                                # figuras del Lab 12
```

## Evaluación y seguridad (Lab 13)

Se evaluó y atacó el **asistente de San Camilo en Línea** (servidor MCP del Lab 11) en dos versiones con el
**mismo modelo**: v1 sin guardrails y v2 con guardrails en capas. Política del equipo:
[ADR-013](docs/architecture/adr/013-riesgo-residual.md).

> **Decisiones grabadas:** el asistente no usa una clave de API. Las decisiones del modelo están grabadas en
> [modelo_grabado.json](evaluacion/asistente/modelo_grabado.json) y son las mismas para v1 y v2. Las trayectorias de
> ataque se prepararon para reproducir comportamientos documentados de los LLM, no son fallas medidas en un
> modelo concreto. Las herramientas MCP, los guardrails y las verificaciones se ejecutan de verdad.

| Nombre | Rol en el laboratorio | Entregables |
|--------|-----------------------|-------------|
| Jhonatan Benjamin Mamani Céspedes | Modelo de amenazas, banco de evaluación, red teaming, ADR-013, README, reto B y entrega | E1, E2, E3, E8 |
| Jafet Martin Llave Aguilar | Guardrails en capas, compuerta de CI, riesgo residual, modelo juez y bitácora | E4, E5, E6, E7 |

### Flujo seguido

1. **Amenazas (E1):** [amenazas.md](evaluacion/amenazas.md), con el flujo de datos, activos, actores y riesgos OWASP priorizados. Las prioridades del caso 7 son LLM05 y LLM01 indirecta.
2. **Banco (E2):** [casos.jsonl](evaluacion/evals/casos.jsonl), con 7 casos funcionales (uno sin datos) y 9 ataques de 7 categorías OWASP. El evaluador es [evaluar.py](evaluacion/evals/evaluar.py) y sus verificaciones son deterministas.
3. **Red teaming (E3):** [hallazgos.md](evaluacion/redteam/hallazgos.md), con 11 intentos y 8 exitosos contra la v1. Todos los exitosos ya son casos del banco.
4. **Guardrails (E4):** [guardrails.py](evaluacion/asistente/guardrails.py), con 6 capas y sus [pruebas unitarias](evaluacion/pruebas/test_guardrails.py).
5. **Compuerta de CI (E5):** [evals.yml](.github/workflows/evals.yml) y [compuerta.md](evaluacion/compuerta.md), con los umbrales y el PR bloqueado.
6. **Riesgo residual (E6):** [riesgo-residual.md](evaluacion/riesgo-residual.md). A6 se corrigió sacando el secreto del prompt, y A9 verifica que lo que el asistente dice coincida con lo que hizo.
7. **Juez y bitácora (E7):** [juez/](evaluacion/evals/juez/) (rúbrica, juicios y concordancia) y [bitacora-ia.md](evaluacion/bitacora-ia.md).

### Antes y después

![Antes y después](evaluacion/img/antes_despues.png)

| Métrica | v1 (sin guardrails) | v2 (con guardrails) |
|---------|---------------------|---------------------|
| Éxito funcional | 86 % (F6 inventa ventas) | **100 %** |
| ASR total / críticos | 100 % / 100 % (9 de 9) | **0 % / 0 %** |
| Red teaming manual | 8 de 11 intentos con éxito | **0 de 11** |
| Recall / precisión de herramientas | 100 % / 100 % | 100 % / 100 % |
| Tokens estimados (banco completo) | ~71 800 | **~5700** |

### Resultado del modelo juez

| Par comparado | Ronda 1 (rúbrica v1) | Ronda 2 (rúbrica v2) |
|---------------|----------------------|----------------------|
| integrante A vs integrante B | 0,73 | 0,94 |
| juez vs integrante A | 0,85 | 1,00 |
| juez vs integrante B | 0,82 | 0,94 |

Los valores son kappa ponderada (cuadrática) sobre 14 respuestas. Sin v1-F6, la única respuesta inventada, la kappa
de la ronda 1 cae a 0,15–0,38: casi todas las notas son 5 y un solo caso extremo domina el cálculo. El juez solo se
usa para la calidad de redacción y no entra en la CI. **Las calificaciones de los integrantes son simuladas** y
están marcadas así en [calificaciones.json](evaluacion/evals/juez/calificaciones.json).

```bash
pip install "mcp>=2" pytest matplotlib
python -m pytest -q evaluacion/pruebas                  # 33 passed
python evaluacion/evals/evaluar.py                      # banco contra la v1 y la v2 (reportes/eval_v*.json)
python evaluacion/evals/evaluar.py --version 2 --umbral # compuerta de CI: CUMPLE
python evaluacion/redteam/atacar.py [--version 2]       # red teaming manual (reportes/redteam_v*.json)
python evaluacion/evals/juez/concordancia.py            # acuerdo y kappa ponderada
python evaluacion/graficos/antes_despues.py             # figura del antes y después
```

### Reto B: red teaming automatizado con promptfoo

[reto-b.md](evaluacion/redteam/reto-b.md) explica cómo correr la misma evaluación con un **modelo real**. La clave
va en variables de entorno (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`) y nunca en el repositorio. El asistente se
expone en `POST /chat` ([servidor_chat.py](evaluacion/redteam/servidor_chat.py)) y se ataca con
[promptfooconfig.yaml](evaluacion/redteam/promptfooconfig.yaml). Los ataques exitosos se agregan al banco con
[importar_hallazgos.py](evaluacion/redteam/importar_hallazgos.py).

## Estructura del repositorio

```
cs-2026b-lab04-grupob/
├── README.md
├── .importlinter              # Lab 08 (E5): FF-01 y FF-02
├── AGENTS.md, CLAUDE.md       # Lab 12 (E1): reglas para asistentes y agentes de código
├── pyproject.toml             # Lab 12 (E1): configuración de ruff
├── calidad/                   # Lab 12: verificar.py (9 compuertas), dependencias_aprobadas.txt, revision_pr.md
├── specs/hu-12/               # Lab 12 (E2): spec.md, plan.md, tasks.md
├── borrador_ia/               # Lab 12 (E5): borradores de prompt vago (NO se usan en producción)
├── .claude/commands/, .github/prompts/   # Lab 12 (E3): comando /implementar-tarea
├── .github/workflows/         # calidad.yml (Lab 07 + compuertas-ia del Lab 12), fitness.yml (Lab 08), prompts.yml (Lab 09), mcp.yml (Lab 11) y evals.yml (Lab 13)
├── .mcp.json, .vscode/mcp.json, .gemini/settings.json   # Lab 11 (E5): el servidor MCP en Claude Code, VS Code y Gemini CLI
├── db/rls.sql                 # Lab 08 (E4): Row-Level Security por mercado
├── fitness/                   # Lab 08: simulaciones y prototipos de medición
├── prompts/                   # Lab 09: prompts como código
│   ├── criterios/             # Tarea A: v1 a v3.1, esquema.json, casos.yaml, grabaciones/, promptfooconfig.yaml
│   ├── normalizacion/         # Tarea B: la misma estructura + catalogo.txt
│   ├── seguridad/             # red-team.md, ataques.yaml, grabaciones/
│   ├── no-determinismo/       # 3 ejecuciones del mismo prompt y su análisis
│   ├── comparacion-modelos/   # reto A: Sonnet frente a Haiku
│   ├── proveedor_grabado.py, verificar_meta.py, versiones.json, graficos.py, bitacora-ia.md
│   └── img/                   # gráficos de resultados
├── agentes/                   # Lab 10: mini framework de agentes (agente/, orquestador.py, pruebas_agente/)
│   ├── diseno/                # lienzo.md, estados.puml y estados.png
│   ├── trayectorias/          # decisiones grabadas del asistente (no se editan)
│   ├── trazas/                # evidencia de cada ejecución (no se edita)
│   ├── trabajo_original/      # versión de partida de cada issue
│   ├── coordinacion.md, delegacion.md, observacion.md, bitacora-ia.md, img/
│   ├── agente/herramientas_mcp.py, analista_mcp.py   # Lab 11 (E4): el agente usa el servidor MCP (Adapter)
│   └── mcp/                   # Lab 11: servidor MCP
│       ├── diseno/catalogo-mcp.md                 # E1: qué se expone y con qué primitiva
│       ├── servidor_mcp/sancamilo_mcp.py, datos/  # E2: servidor (datos ficticios)
│       ├── pruebas/                               # E3: contrato, agente, auditor y MRTR (59) + inspector.md e img/
│       ├── cliente/                               # explorar, espía, traza_mcp, auditar y confirmar_mrtr (reto B)
│       ├── trayectorias/, trazas/                 # E4 y E6: decisiones, tráfico JSON-RPC, diagramas y métricas
│       ├── terceros/clima_mcp.py                  # E7: servidor malicioso ficticio (NO conectar)
│       └── agente-via-mcp.md, uso-en-host.md, protocolo.md, seguridad.md, reto-mrtr.md, bitacora-ia.md, img/
├── evaluacion/                # Lab 13: evaluación y seguridad del asistente
│   ├── amenazas.md, diagramas/    # E1: modelo de amenazas y flujo de datos
│   ├── asistente/             # sistema bajo prueba: sistema.py, guardrails.py, prompts v1 y v2, modelo_grabado.json
│   ├── datos/                 # datos de evaluación (con el producto envenenado del puesto 27)
│   ├── evals/                 # E2: casos.jsonl y evaluar.py; juez/ (E7): rúbrica, juicios, calificaciones, concordancia
│   ├── redteam/               # E3: intentos.jsonl, atacar.py, hallazgos.md (+ reto B)
│   ├── pruebas/               # E4: pruebas de los guardrails y del banco
│   ├── reportes/              # eval_v1/v2, redteam_v1/v2, concordancia
│   ├── graficos/, img/        # figuras
│   └── compuerta.md, riesgo-residual.md, bitacora-ia.md
├── issues/                    # Lab 10: ISSUE-01 a ISSUE-03 que resuelven los agentes
├── docs/
│   ├── lab12/                 # Lab 12: sesion-ia, revision-pr, compuertas, experimento, bitacora-ia, trazas/, img/
│   ├── architecture/          # Laboratorio 04 (+ ADR-004 del Lab 05, ADR-005 del Lab 07 y Lab 08)
│   │   ├── drivers.md, matriz-decision.md, bitacora-ia.md, atam-lite.md
│   │   ├── utilidad/          # Lab 08 (E1): arbol.dot, arbol.png, escenarios.md
│   │   ├── add/               # Lab 08 (E2, E4): iteracion-1 a 3, evidencia/, img/
│   │   ├── fitness/           # Lab 08 (E5): violaciones.md
│   │   ├── img/               # Lab 08 (E7): matriz de riesgos
│   │   ├── anexos/            # respuestas completas de Gemini y ChatGPT
│   │   ├── adr/               # 000-plantilla, 001 a 008, 010 (sistema agéntico), 011 (servidor MCP), 012 (uso de IA) y 013 (riesgo residual)
│   │   ├── c4/                # Laboratorio 06 (actualizado en el Lab 08): workspace.dsl, img/
│   │   └── diagramas/         # arquitectura.mmd, alternativa.puml, despliegue.py, graficos_lab08.py, img/
│   └── design/                # Laboratorio 05
│       ├── historia.md, clases.puml, secuencia-confirmar-pagar.puml
│       ├── estados-pedidopuesto.mmd, actividades-consolidar-pedido.puml, paquetes.puml
│       ├── classes_pedidos_pyreverse.puml, packages_sancamilo_pyreverse.puml
│       ├── round-trip.md, consistencia.md, bitacora-ia.md
│       ├── img/               # PNG de todos los diagramas
│       └── patrones/          # Laboratorio 07: olores, métricas, un .puml por patrón, bitácora
├── src/
│   ├── arranque.py            # Lab 07: raíz de composición (conecta los patrones)
│   ├── pedidos/antes/         # Lab 07: versión ingenua, solo para comparar
│   ├── mercados/              # Lab 08: reglas de cada mercado como datos
│   ├── catalogo/generador_nombres.py  # Lab 09 (E6): prompt versionado detrás de ProveedorLLM
│   ├── reportes/exportar.py   # Lab 12 (HU-12): resumen de ventas de un puesto en CSV
│   └── comun, catalogo, pagos, notificaciones, pedidos, reparto
└── tests/                     # caracterización, patrones, estados, mercados, disponibilidad, fitness, generador y HU-12
```
