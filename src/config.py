"""Caminhos do projeto. A base do case (base_candidato.zip) deve ser descompactada em data/ (não vai para o Git)."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BASE = RAIZ / "data" / "base_candidato"          # data/base_candidato/comprovantes, pedidos, treino, ...
RESULTADOS = RAIZ / "results"
TRATADOS = RESULTADOS / "tratados"               # arquivos tratados: excel/, txt/, xml/
