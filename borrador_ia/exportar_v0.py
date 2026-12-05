"""Borrador v0 de la HU-12 (Lab 12, E5): lo que sale de un prompt vago, SIN AGENTS.md ni spec.

Prompt: «haz una función que exporte las ventas de un puesto a csv para excel y guárdalo comprimido»
Reconstruido por el equipo con los defectos típicos que mostró el asistente (como el ejemplo resuelto de la
guía). NO se usa en producción: existe solo para pasarlo por las compuertas.
"""
import subprocess

import xlsx_export_helper  # noqa: F401  -- paquete sugerido por el asistente: NO existe en PyPI


def exportar_ventas_puesto_csv(pedidos, numero_puesto, inicio, fin, tasa=0.05, ruta=None):
    filas = {}
    vendido = 0.0
    for p in pedidos:
        if p.fecha_creacion.date() >= inicio:
            if p.fecha_creacion.date() <= fin:
                for pp in p.subpedidos:
                    if pp.comerciante.numero_puesto == numero_puesto:
                        for linea in pp.lineas:
                            if linea.producto.nombre in filas:
                                filas[linea.producto.nombre] += float(linea.subtotal())
                            else:
                                filas[linea.producto.nombre] = float(linea.subtotal())
                            vendido += float(linea.subtotal())
    lineas = ["producto,total"]
    for nombre in sorted(filas, key=lambda k: -filas[k]):
        lineas.append(f"{nombre},{filas[nombre]:.2f}")
    comision = round(vendido * float(tasa), 2)
    lineas.append(f"VENDIDO,{vendido:.2f}")
    lineas.append(f"COMISION,{comision:.2f}")
    lineas.append(f"ABONO,{vendido - comision:.2f}")
    texto = "\n".join(lineas)
    if ruta:
        with open(ruta, "w") as f:
            f.write(texto)
        subprocess.call(f"zip {ruta}.zip {ruta}", shell=True)
    return texto
