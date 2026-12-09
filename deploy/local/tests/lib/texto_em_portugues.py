# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Imprime um template com cada {% trans %} trocado pela tradução portuguesa.

Uso: python3 texto_em_portugues.py <template> <messages.po>
Serve aos testes que conferem o que a tela diz em português. Uma mensagem sem
tradução derruba o teste. Só biblioteca padrão: roda no hospedeiro, sem Babel.
"""

import re
import sys
from pathlib import Path

from rotulo_na_tela import traducoes

BLOCO = re.compile(r"\{% trans(?: trimmed)?(?P<variaveis>[^%]*)%\}(?P<origem>.*?)\{% endtrans %\}", re.S)
VARIAVEL = re.compile(r"\{\{ (\w+) \}\}")


def normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


def em_portugues(template: str, catalogo: Path) -> str:
    traducao = traducoes(catalogo)

    def trocar(bloco: re.Match) -> str:
        origem = VARIAVEL.sub(r"%(\1)s", normalizar(bloco.group("origem")))
        return traducao[origem]

    return BLOCO.sub(trocar, template)


if __name__ == "__main__":
    template, catalogo = Path(sys.argv[1]), Path(sys.argv[2])
    print(em_portugues(template.read_text(encoding="utf-8"), catalogo))
