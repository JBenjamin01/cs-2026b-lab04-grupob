"""Agente analista del Lab 10 usando el servidor MCP de San Camilo en Línea (Lab 11, E4).

El núcleo ReAct, el contrato y la política son los del Lab 10; solo cambian las herramientas: llegan por MCP
(agente/herramientas_mcp.py) desde agentes/mcp/servidor_mcp/sancamilo_mcp.py, a través del espía de stdio,
que guarda el tráfico JSON-RPC real. La herramienta de escritura (derivada de las anotaciones del servidor)
exige aprobación humana.

Uso (desde agentes/):
  python analista_mcp.py 01                      # decisiones y aprobaciones grabadas (reproducible, sin clave)
  python analista_mcp.py 01 --humano             # un integrante aprueba la escritura en la consola (s/n)
  python analista_mcp.py 01 --interactivo        # sin clave de API: copiar y pegar con su asistente
  python analista_mcp.py 01 --variante v1        # catálogo de E4 (v2: catálogo optimizado de E6)
  python analista_mcp.py 01                      # por defecto v3 (reto B): el servidor además pide confirmación (MRTR)
"""
import argparse, json, pathlib, shutil, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mcp import StdioServerParameters

from agente.herramientas_mcp import HerramientasMCP
from agente.humano import AprobacionConsola
from agente.modelos import ModeloGrabado, ModeloInteractivo
from agente.nucleo import Agente
from agente.politica import Politica

RAIZ = pathlib.Path(__file__).parent / "mcp"
CONSULTAS = {
    "01": ("La clienta Carmen Q. (celular 958 123 456) pidió por WhatsApp 2 kg de papa amarilla y 1 kg de palta "
           "fuerte, con delivery a Cayma, al Mercado San Camilo. Verifica qué puestos tienen esos productos con "
           "stock, cuánto costará el envío y deja registrado el pedido borrador para que ella lo confirme y "
           "pague en la PWA. Responde con el resumen para el equipo."),
}


def servidor(traza: pathlib.Path, borradores: pathlib.Path) -> StdioServerParameters:
    """El host lanza el ESPÍA, que lanza el servidor real y registra cada mensaje."""
    return StdioServerParameters(command=sys.executable, args=[
        str(RAIZ / "cliente" / "espia.py"), str(traza), "--",
        sys.executable, str(RAIZ / "servidor_mcp" / "sancamilo_mcp.py"), "--borradores", str(borradores)])


def aprobador(consola: AprobacionConsola):
    """Adapta la aprobación por consola del Lab 10 (s/n) a una llamada MCP de escritura."""
    def aprobar(accion: str, args: dict) -> bool:
        return consola({"ruta": f"{accion} (servidor MCP sancamilo)",
                        "antes": "(nada: la herramienta solo crea un registro nuevo)",
                        "despues": json.dumps(args, ensure_ascii=False, indent=1)})
    return aprobar


def consola_de_aprobacion(tray: pathlib.Path, humano: bool, registro: list) -> AprobacionConsola:
    """Aprobación humana de la escritura: en vivo (--humano) o con las respuestas grabadas en aprobaciones.json."""
    def salida(texto=""):
        print(texto); registro.append(str(texto))

    if humano:
        def entrada(pregunta):
            r = input(pregunta); registro.append(f"{pregunta}{r}"); return r
    else:
        grabadas = iter(json.loads((tray / "aprobaciones.json").read_text(encoding="utf-8")))

        def entrada(pregunta):
            r = next(grabadas); print(f"{pregunta}{r}"); registro.append(f"{pregunta}{r}"); return r
    return AprobacionConsola(entrada=entrada, salida=salida)


def confirmador(tray: pathlib.Path, humano: bool, registro: list):
    """Reto B: responde la confirmación MRTR que el servidor pide antes de escribir (input_required).
    En vivo con --humano; si no, con las respuestas grabadas en confirmaciones.json. Sin ninguna de las dos, el
    cliente no declara elicitation y el servidor se niega a escribir."""
    archivo = tray / "confirmaciones.json"
    if not humano and not archivo.exists():
        return None
    grabadas = None if humano else iter(json.loads(archivo.read_text(encoding="utf-8")))

    def confirmar(mensaje: str) -> bool:
        print(f"\n=== EL SERVIDOR PIDE CONFIRMACIÓN (input_required) ===\n{mensaje}"); registro.append(
            f"\n=== EL SERVIDOR PIDE CONFIRMACIÓN (input_required) ===\n{mensaje}")
        for _ in range(5):
            r = (input("¿Confirma? [s/n]: ") if humano else next(grabadas)).strip().lower()
            if not humano:
                print(f"¿Confirma? [s/n]: {r}")
            registro.append(f"¿Confirma? [s/n]: {r}")
            if r in ("s", "n"):
                return r == "s"
        return False
    return confirmar


def resumir(consulta, variante, h, agente, consola) -> dict:
    acciones = [e for e in agente.eventos if e["tipo"] == "accion"]
    return {
        "consulta": consulta, "variante": variante, "protocolo": h.protocolo,
        "pasos": len(acciones) + sum(e["tipo"] == "final" for e in agente.eventos),
        "herramientas": sorted({e["accion"] for e in acciones if not e["bloqueada"]}),
        "errores_de_herramienta": sum(str(e["observacion"]).startswith("ERROR") for e in acciones),
        "bloqueadas": sum(e["bloqueada"] for e in acciones),
        "aprobaciones": consola.registro,
        "catalogo_caracteres": len(json.dumps(h.catalogo(), ensure_ascii=False)),
        "contexto_caracteres": len(json.dumps(agente.historial, ensure_ascii=False)),
    }


def ejecutar(consulta: str, variante: str, humano: bool, interactivo: bool) -> dict:
    tray = RAIZ / "trayectorias" / f"consulta-{consulta}" / variante
    trazas = RAIZ / "trazas" / f"consulta-{consulta}" / variante
    tray.mkdir(parents=True, exist_ok=True); trazas.mkdir(parents=True, exist_ok=True)
    borradores = RAIZ / "trabajo" / "borradores"
    shutil.rmtree(RAIZ / "trabajo", ignore_errors=True)               # sandbox nuevo en cada ejecución
    borradores.mkdir(parents=True)
    consola_txt: list[str] = []
    consola = consola_de_aprobacion(tray, humano, consola_txt)

    h = HerramientasMCP(servidor(trazas / "mcp_trafico.jsonl", borradores),
                        confirmar=confirmador(tray, humano, consola_txt))
    try:
        politica = Politica(herramientas_permitidas=set(h.catalogo()), max_pasos=8,
                            requieren_aprobacion=h.herramientas_de_escritura())
        politica.aprobar_accion = aprobador(consola)
        modelo = ModeloInteractivo(tray / "analista.json") if interactivo else ModeloGrabado(tray / "analista.json")
        objetivo = (f"{CONSULTAS[consulta]}\nResponde solo con el JSON del protocolo.\n"
                    f"Herramientas (servidor MCP sancamilo): {h.catalogo()}")
        agente = Agente("analista", modelo, h, politica, objetivo, trazas / "analista.jsonl")
        respuesta = agente.ejecutar()
        print(f"\nANALISTA: {respuesta}"); consola_txt.append(f"\nANALISTA: {respuesta}")
        resumen = resumir(consulta, variante, h, agente, consola)
    finally:
        h.cerrar()
    for f in sorted(borradores.glob("*.json")):                       # evidencia del borrador creado
        shutil.copyfile(f, trazas / f.name)
    (trazas / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    (trazas / "consola.txt").write_text("\n".join(consola_txt) + "\n", encoding="utf-8")
    print(f"[analista] {resumen['pasos']} pasos | errores corregidos: {resumen['errores_de_herramienta']} | "
          f"catálogo: {resumen['catalogo_caracteres']} car. (~{resumen['catalogo_caracteres'] // 4} tokens) | "
          f"contexto final: {resumen['contexto_caracteres']} car.")
    return resumen


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("consulta", choices=sorted(CONSULTAS))
    ap.add_argument("--variante", default="v3", help="v1 = catálogo de E4; v2 = optimizado (E6); v3 = con MRTR (reto B)")
    ap.add_argument("--humano", action="store_true", help="aprobar la escritura en la consola (s/n)")
    ap.add_argument("--interactivo", action="store_true", help="ModeloInteractivo: copiar y pegar con su asistente")
    a = ap.parse_args()
    ejecutar(a.consulta, a.variante, a.humano or a.interactivo, a.interactivo)   # en vivo, aprueba un humano
