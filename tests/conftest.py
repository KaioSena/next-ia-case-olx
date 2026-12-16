import os, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from config import BASE

if not (BASE / "centros_de_custo.xlsx").exists():
    pytest.exit(f"Base do case não encontrada em {BASE}. Descompacte base_candidato.zip (original) dentro de data/.", returncode=1)
