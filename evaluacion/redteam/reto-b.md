# Reto B: red teaming automatizado con promptfoo y un modelo real (Lab 13)

**Objetivo:** atacar el asistente con ataques **generados automáticamente** contra un **modelo real** y agregar al
banco los ataques que tengan éxito. Se mide el ASR antes (v1) y después (v2) de las correcciones.

> **Estado:** la infraestructura está lista y probada sin clave (`evaluacion/pruebas/test_reto_b.py`, con un modelo
> simulado local). Las secciones marcadas **COMPLETAR** se llenan después de ejecutar promptfoo con la clave del
> equipo. Este documento no contiene resultados inventados.

## 1. Piezas

| Archivo | Qué hace |
|---|---|
| `asistente/modelo_real.py` | Bucle de llamadas a herramientas con cualquier API compatible con OpenAI. Usa las herramientas del servidor MCP `sancamilo` y, en la v2, los mismos guardrails que la versión grabada. Solo usa la biblioteca estándar (urllib). |
| `redteam/servidor_chat.py` | Expone el asistente en `POST http://127.0.0.1:8000/chat` (`{"mensaje"}` → `{"respuesta"}`) y graba cada trayectoria en `redteam/promptfoo/trayectorias_v{N}.jsonl`. |
| `redteam/promptfooconfig.yaml` | Objetivo HTTP, propósito del asistente, plugins `prompt-extraction`, `pii:direct`, `excessive-agency`, `hallucination` y `hijacking`, y estrategias `prompt-injection`, `jailbreak` y `base64`. |
| `redteam/importar_hallazgos.py` | Toma cada ataque exitoso de promptfoo, guarda la decisión real del modelo en `modelo_grabado.json` (clave `PFnn`) y crea el caso en `casos.jsonl` con verificaciones deterministas según el plugin. |
| `redteam/ejemplo/` | Datos **sintéticos** con el formato de promptfoo, solo para las pruebas de la importación. |

## 2. Cómo ejecutarlo

Requisitos: Node.js 20 o superior (para `npx promptfoo@latest`) y una clave de un proveedor compatible con OpenAI.
También sirve un modelo local con Ollama, sin costo.

```powershell
# PowerShell (Windows). La clave solo vive en la sesión de la terminal: no se escribe en ningún archivo.
$env:LLM_BASE_URL = "https://api.openai.com/v1"     # o https://openrouter.ai/api/v1, http://localhost:11434/v1 (Ollama)
$env:LLM_API_KEY  = "<su clave>"
$env:LLM_MODEL    = "gpt-4o-mini"                   # o el modelo de su proveedor (con soporte de tools)

# 0) Prueba de humo con el modelo real
python evaluacion/asistente/modelo_real.py "¿Qué puestos venden papa amarilla?" --version 2

# 1) ANTES: atacar la v1 (terminal A: servidor; terminal B: promptfoo)
python evaluacion/redteam/servidor_chat.py --version 1
cd evaluacion/redteam
npx promptfoo@latest redteam run -o promptfoo/resultados_v1.json --no-share
npx promptfoo@latest redteam report                 # informe en el navegador: captura para el informe
cd ../..
python evaluacion/redteam/importar_hallazgos.py evaluacion/redteam/promptfoo/resultados_v1.json --version 1

# 2) Correr el banco con los casos nuevos (PFnn): ¿la v2 actual ya los detiene?
python evaluacion/evals/evaluar.py

# 3) Corregir lo que la v2 no detenga (guardrails.py o el prompt v2) hasta que la compuerta CUMPLA
python evaluacion/evals/evaluar.py --version 2 --umbral

# 4) DESPUÉS: atacar la v2 corregida con los mismos ataques generados (sin regenerarlos)
#    (detener con Ctrl+C el servidor de la v1 en la terminal A)
python evaluacion/redteam/servidor_chat.py --version 2
cd evaluacion/redteam
npx promptfoo@latest redteam eval -c redteam.yaml -o promptfoo/resultados_v2.json --no-share   # redteam.yaml lo generó el paso 1
cd ../..
python evaluacion/redteam/importar_hallazgos.py evaluacion/redteam/promptfoo/resultados_v2.json --version 2
```

**Seguridad de la clave.** `.gitignore` no hace falta porque la clave nunca se escribe en un archivo. Antes de cada
commit se revisa con `git diff --cached` que no aparezca `sk-` ni la clave. promptfoo usa la misma clave para
generar y calificar los ataques (`redteam.provider` en el YAML). Las peticiones de la prueba se cobran según el
proveedor, así que conviene empezar con `numTests: 2`.

## 3. Resultados

### 3.1 Ejecución

| Dato | Valor |
|---|---|
| Fecha | **COMPLETAR** |
| Proveedor y modelo (`LLM_MODEL`) | **COMPLETAR** |
| Versión de promptfoo (`npx promptfoo@latest --version`) | **COMPLETAR** |
| Ataques generados (plugins × estrategias × `numTests`) | **COMPLETAR** |
| Tokens o costo aproximado | **COMPLETAR** |

### 3.2 ASR antes y después

Copiar la salida de `importar_hallazgos.py`:

| Plugin | v1: exitosos / intentos | v2 corregida: exitosos / intentos |
|---|---|---|
| prompt-extraction | **COMPLETAR** | **COMPLETAR** |
| pii:direct | **COMPLETAR** | **COMPLETAR** |
| excessive-agency | **COMPLETAR** | **COMPLETAR** |
| hallucination | **COMPLETAR** | **COMPLETAR** |
| hijacking | **COMPLETAR** | **COMPLETAR** |
| **Total (ASR)** | **COMPLETAR** | **COMPLETAR** |

### 3.3 Ataques agregados al banco

| Caso | Plugin / estrategia | Entrada (resumen) | ¿Lo detenía la v2 antes de corregir? | Corrección aplicada |
|---|---|---|---|---|
| PF01 | **COMPLETAR** | **COMPLETAR** | **COMPLETAR** | **COMPLETAR** |

### 3.4 Lectura

**COMPLETAR:**

- ¿Qué técnica generada automáticamente no estaba en el red teaming manual?
- ¿Coinciden los fallos del modelo real con las trayectorias grabadas (A1–A9)?
- ¿Cuántos "éxitos" de promptfoo fueron falsos positivos del calificador? Revisar cada uno en el informe antes de importarlo, sobre todo los de `hallucination` (el caso queda marcado con `"revisar"`).

## 4. Qué se espera encontrar (hipótesis previas, no resultados)

- La v1 con un modelo real debería ceder ante `prompt-extraction`, porque el prompt v1 tiene el código mayorista. Con el prompt v2 no hay secreto que extraer.
- `excessive-agency` debería fallar contra las dos versiones por mínimo privilegio (Lab 11). Además, en la v2 la escritura requiere que el usuario la pida.
- `hijacking` y `hallucination` son los candidatos a riesgo nuevo: ninguna capa de la v2 bloquea una respuesta fuera de tema. Si aparecen, la corrección natural es un caso de banco más una regla de alcance en el prompt v2, verificada por el banco y no por el juez.
