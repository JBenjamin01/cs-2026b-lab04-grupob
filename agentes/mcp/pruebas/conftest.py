import sys
from pathlib import Path

MCP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MCP / "servidor_mcp"))
sys.path.insert(0, str(MCP / "cliente"))
sys.path.insert(0, str(MCP.parent))                       # agentes/: paquete agente del Lab 10
sys.path.insert(0, str(MCP.parents[1] / "src"))
