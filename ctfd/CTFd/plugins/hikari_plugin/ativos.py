# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Endereço público das folhas de estilo e scripts do plugin, com a versão no fim.

A versão é a data de modificação do arquivo: muda quando ele muda, e o
navegador deixa de usar a cópia guardada da versão anterior.
"""

from pathlib import Path

PASTA = Path(__file__).resolve().parent / "assets"
PREFIXO = "/plugins/hikari_plugin/assets"


def endereco_versionado(nome: str) -> str:
    versao = int((PASTA / nome).stat().st_mtime)
    return f"{PREFIXO}/{nome}?v={versao}"
