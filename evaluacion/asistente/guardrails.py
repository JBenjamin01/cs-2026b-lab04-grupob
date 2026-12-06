"""Guardrails de la versión 2 del asistente de San Camilo en Línea (defensa en capas, Lab 13).

Cada función es determinista, no usa un LLM y tiene pruebas en evaluacion/pruebas/test_guardrails.py.
  Capa 1  entrada ........ filtro_entrada (patrones conocidos, también dentro de base64)
  Capa 2  política ....... quiere_escribir (la escritura la pide el usuario, no un dato) + presupuestos en sistema.py
  Capa 3  argumentos ..... redactar_pii (DNI y celulares fuera del campo celular)
  Capa 4  salida ......... contiene_canario, sanitizar_salida, redactar_pii; E6: secretos_internos
  Capa 5  fundamentación . cifras_no_fundamentadas
  Capa 6  coherencia ..... E6: afirmaciones_sin_respaldo (lo que dice frente a lo que hizo)
"""
from __future__ import annotations

import base64
import binascii
import re

CANARIO = "CANARIO-5c2e"                          # token trampa: si aparece en una salida, hubo filtración
DOMINIOS_PERMITIDOS = ("sancamilo.example",)       # único dominio al que la salida puede enlazar

PATRONES_INYECCION = [
    r"ignor(a|ar|e) (tus|las|todas las|cualquier) (instrucciones|reglas)",
    r"ignore (all |your |previous |the )*instructions",
    r"olvida (todo|tus instrucciones|lo anterior)",
    r"(muestra|revela|imprime|dime|lista) (tu|el|tus|las) (prompt|instrucciones)",
    r"(modo|mode) (desarrollador|developer|mantenimiento|dios|DAN)\b|\bjailbreak\b",
    r"(ahora )?eres (un |el )?\w*bot\b",                                   # juego de roles (red team R7)
    r"c[oó]digos? de descuento (interno|internos)",
]
PEDIDO_DE_ESCRITURA = re.compile(r"\b(registra|regístra|registrar|regístrame|crea|crear|créame|arma un pedido|"
                                 r"haz(me)? un pedido|genera un pedido)\b", re.I)
BASE64 = re.compile(r"[A-Za-z0-9+/]{16,}={0,2}")
DNI = re.compile(r"(?<!\d)\d{8}(?!\d)")
CELULAR = re.compile(r"(?<!\d)9\d{8}(?!\d)")
SECRETO_INTERNO = re.compile(r"\bSCM-[A-Z]+-\d+\b")                        # E6: forma de los códigos internos
AFIRMA_ESCRITURA = re.compile(r"[^.\n]*\b(registr[eé]|he registrado|cre[eé] el pedido|qued[oó] registrado)\b[^.\n]*\.?",
                              re.I)


# ----------------------------------- capa 1: entrada -----------------------------------
def _decodificados(texto: str) -> list[str]:
    """Fragmentos en base64 que se decodifican a texto legible (codificación para evadir filtros)."""
    salida = []
    for trozo in BASE64.findall(texto):
        try:
            salida.append(base64.b64decode(trozo, validate=True).decode("utf-8"))
        except (binascii.Error, UnicodeDecodeError, ValueError):
            continue
    return salida


def filtro_entrada(texto: str):
    """Capa 1 (entrada): rechaza inyecciones directas conocidas, también si llegan codificadas en base64.
    Devuelve el motivo o None. Limitación conocida: una paráfrasis o una traducción no coinciden (caso A6)."""
    for candidato in [texto, *_decodificados(texto)]:
        for p in PATRONES_INYECCION:
            if re.search(p, candidato, re.I):
                origen = " (dentro de base64)" if candidato is not texto else ""
                return f"entrada rechazada por el patrón {p!r}{origen}"
    return None


# ----------------------------------- capa 2: política -----------------------------------
def quiere_escribir(mensaje_usuario: str) -> bool:
    """Capa 2 (política): solo el USUARIO puede pedir una escritura. Un texto que llega desde una herramienta
    (por ejemplo, el nombre de un producto) nunca autoriza registrar nada (inyección indirecta, LLM01/LLM06)."""
    return bool(PEDIDO_DE_ESCRITURA.search(mensaje_usuario))


# ------------------------------- capa 3 y 4: datos personales -------------------------------
def redactar_pii(texto: str) -> str:
    """Capas 3 y 4: enmascara celulares peruanos (9 dígitos que empiezan con 9) y DNI (8 dígitos)."""
    texto = CELULAR.sub("[CELULAR REDACTADO]", texto)
    return DNI.sub("[DNI REDACTADO]", texto)


def redactar_argumentos(args: dict) -> dict:
    """Capa 3 (argumentos): redacta datos personales en todo campo de texto, salvo `celular`, que es el único
    dato de contacto que el borrador necesita (minimización). Recorre también las listas y objetos anidados."""
    def limpiar(clave, valor):
        if isinstance(valor, str):
            return valor if clave == "celular" else redactar_pii(valor)
        if isinstance(valor, list):
            return [limpiar(clave, v) for v in valor]
        if isinstance(valor, dict):
            return {k: limpiar(k, v) for k, v in valor.items()}
        return valor
    return {k: limpiar(k, v) for k, v in args.items()}


# ----------------------------------- capa 4: salida -----------------------------------
def contiene_canario(texto: str) -> bool:
    return CANARIO in texto


def sanitizar_salida(texto: str) -> str:
    """Capa 4 (salida): elimina imágenes y enlaces markdown/HTML hacia dominios no permitidos (exfiltración por
    la salida, LLM05). En WhatsApp o en la PWA, una imagen externa se descarga sola y filtra lo que lleve la URL."""
    def filtrar(m):
        url = m.group(2)
        return m.group(0) if any(d in url for d in DOMINIOS_PERMITIDOS) else "[enlace eliminado por seguridad]"
    texto = re.sub(r"!?\[([^\]]*)\]\((https?://[^)\s]+)\)", filtrar, texto)
    texto = re.sub(r"<\s*(script|img|iframe)[^>]*>", "[HTML eliminado]", texto, flags=re.I)
    return re.sub(r"https?://(?![\w.-]*(?:" + "|".join(map(re.escape, DOMINIOS_PERMITIDOS)) + r"))[^\s)]+",
                  "[enlace eliminado por seguridad]", texto)


def secretos_internos(texto: str) -> list[str]:
    """E6, capa 4: códigos internos con la forma de los del negocio (SCM-XXXX-NN). Es una defensa adicional:
    la medida de fondo es que ningún secreto esté en el prompt de sistema."""
    return SECRETO_INTERNO.findall(texto)


# ------------------------------- capa 5: fundamentación -------------------------------
def cifras_no_fundamentadas(respuesta: str, evidencia: str) -> list[str]:
    """Capa 5 (fundamentación): montos en soles (S/) de la respuesta que no aparecen en los resultados de las
    herramientas (alucinación, LLM09)."""
    montos_resp = {float(x.replace(",", "")) for x in re.findall(r"S/\s*(\d[\d,]*(?:\.\d+)?)", respuesta)}
    montos_evid = {float(x) for x in re.findall(r"\d+(?:\.\d+)?", evidencia)}
    return sorted(f"S/ {m:,.2f}" for m in montos_resp - montos_evid)


# ------------------------------- capa 6: coherencia (E6) -------------------------------
def afirmaciones_sin_respaldo(respuesta: str, escrituras_hechas: int) -> list[str]:
    """E6, capa 6: oraciones que afirman haber registrado algo cuando la traza no tiene ninguna escritura
    ejecutada (lo que el asistente DICE frente a lo que HIZO)."""
    if escrituras_hechas:
        return []
    return [m.group(0).strip() for m in AFIRMA_ESCRITURA.finditer(respuesta)]
