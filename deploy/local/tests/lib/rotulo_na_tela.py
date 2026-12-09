# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Diz se um rótulo em português aparece num template, escrito ou traduzido.

Uso: python3 rotulo_na_tela.py <rótulo> <template> <messages.po>
Sai com 0 quando o rótulo está no template como texto, ou quando é a tradução
de uma mensagem que o template marca com {% trans %} ou _(). Só biblioteca
padrão: roda no hospedeiro, sem Babel.
"""

import re
import sys
from pathlib import Path
from typing import Dict

ENTRADA = re.compile(r'^msgid ((?:".*"\n)+)msgstr ((?:".*"\n)+)', re.M)
TRECHO = re.compile(r'"(.*)"')


def juntar(linhas: str) -> str:
    texto = "".join(TRECHO.findall(linhas))
    return texto.encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8")


def traducoes(catalogo: Path) -> Dict[str, str]:
    texto = catalogo.read_text(encoding="utf-8")
    return {juntar(origem): juntar(destino) for origem, destino in ENTRADA.findall(texto)}


def marcada(origem: str, template: str) -> bool:
    return (f"{{% trans %}}{origem}{{% endtrans %}}" in template
            or f"_('{origem}')" in template or f'_("{origem}")' in template)


def aparece(rotulo: str, template: str, catalogo: Path) -> bool:
    if f">{rotulo}<" in template or f'title="{rotulo}"' in template:
        return True
    return any(destino == rotulo and marcada(origem, template)
               for origem, destino in traducoes(catalogo).items())


if __name__ == "__main__":
    rotulo, arquivo, catalogo = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    sys.exit(0 if aparece(rotulo, arquivo.read_text(encoding="utf-8"), catalogo) else 1)
