"""HU-12 · Exportar el resumen de ventas de un puesto en CSV para Excel (Lab 12)."""
from __future__ import annotations

PREFIJOS_PELIGROSOS = ("=", "+", "-", "@")


def _celda_segura(texto: str) -> str:
    """Evita que Excel interprete el texto como fórmula (OWASP, CSV Injection): antepone un apóstrofo."""
    return "'" + texto if texto.startswith(PREFIJOS_PELIGROSOS) else texto
