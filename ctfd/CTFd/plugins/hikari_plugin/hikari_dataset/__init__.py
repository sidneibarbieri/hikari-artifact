# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Pacote científico de uma edição: os dados da prova, pseudonimizados, num formato estável.

Toda edição conduzida no Hikari exporta o mesmo conjunto de tabelas, com o mesmo
esquema versionado, para que pesquisadores comparem provas diferentes sem
reescrever a leitura dos dados. O operador exporta com
deploy/local/scripts/exportar_dados_da_edicao.sh <chave> <pasta>.
"""

from .esquema import TABELAS, VERSAO_DO_ESQUEMA
from .exportador import exportar

__all__ = ["TABELAS", "VERSAO_DO_ESQUEMA", "exportar"]
