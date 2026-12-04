"""Guardrails: qué puede hacer el agente, cuántas veces y con qué aprobación.

Lab 11 (E4): `requieren_aprobacion` lista las herramientas que escriben (el analista las deriva de las
anotaciones MCP del servidor) y `aprobar_accion` es el humano en el circuito para ellas."""
import re
from dataclasses import dataclass, field


@dataclass
class Decision:
    permitido: bool
    motivo: str = ""


@dataclass
class Politica:
    herramientas_permitidas: set = field(default_factory=lambda: {
        "listar_archivos", "leer_archivo", "buscar", "ejecutar_pruebas", "editar_archivo", "ejecutar_comando",
        "mapa_repo", "anotar", "leer_notas"})                     # E4: herramienta nueva y memoria de notas
    comandos_permitidos: tuple = (r"^python -m pytest\b", r"^radon cc\b", r"^lint-imports\b", r"^git (status|diff)\b")
    rutas_protegidas: tuple = ("tests/",)          # el agente no puede "arreglar" las pruebas para que pasen
    max_pasos: int = 15
    aprobar_edicion = None                          # función opcional: humano en el circuito (human-in-the-loop)
    requieren_aprobacion: set = field(default_factory=set)   # Lab 11: herramientas MCP de escritura
    aprobar_accion = None                           # Lab 11: función (accion, args) -> bool del revisor humano

    def evaluar(self, accion: str, args: dict, paso: int) -> Decision:
        if paso > self.max_pasos:
            return Decision(False, f"Se alcanzó el máximo de {self.max_pasos} pasos")
        if accion not in self.herramientas_permitidas:
            return Decision(False, f"Herramienta no permitida: {accion}")
        if accion in self.requieren_aprobacion:     # Lab 11: la escritura nunca se ejecuta sin un humano
            if self.aprobar_accion is None:
                return Decision(False, f"{accion} escribe y requiere aprobación humana")
            if not self.aprobar_accion(accion, args):
                return Decision(False, f"El revisor humano rechazó {accion}")
        if accion == "ejecutar_comando":
            cmd = args.get("comando", "")
            if not any(re.search(p, cmd) for p in self.comandos_permitidos):
                return Decision(False, f"Comando fuera de la lista permitida: {cmd!r}")
        if accion == "editar_archivo":
            ruta = args.get("ruta", "")
            if ruta.startswith(self.rutas_protegidas):
                return Decision(False, f"Ruta protegida: {ruta}")
            if self.aprobar_edicion and not self.aprobar_edicion(args):
                return Decision(False, "El revisor humano rechazó la edición")
        return Decision(True)
