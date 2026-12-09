# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Confere se cada template usa apenas atributos que o seu DTO declara.

Um atributo que o template pede e o modelo não tem só falha quando alguém abre
a página: o Jinja levanta UndefinedError e a tela responde 500. Foi assim que a
porta de entrada do SIEM caiu depois de um campo ser renomeado no modelo sem o
template acompanhar. A checagem é estática e roda antes de qualquer implantação.
"""

import re
import sys
from pathlib import Path
from typing import List, Set

RAIZ = Path(__file__).resolve().parents[3]
PLUGIN = RAIZ / "ctfd/CTFd/plugins/hikari_plugin"

# Cada linha diz: neste template, esta variável carrega este modelo.
CONTRATOS = [
    ("templates/hikari-siem.html", "mapa", "hikari_kibana_gateway/summary.py", "MapaDaEvidencia"),
    ("templates/hikari-siem.html", "fonte", "hikari_kibana_gateway/summary.py", "FonteDeEvidencia"),
    ("templates/hikari-siem.html", "atalho", "hikari_kibana_gateway/summary.py", "AtalhoDeCaca"),
    ("templates/hikari-live.html", "board", "hikari_live/dto.py", "LiveBoard"),
]

CAMPO = re.compile(r"^    ([a-z_][a-z0-9_]*)\s*:", re.M)


def campos_do_modelo(caminho: Path, classe: str) -> Set[str]:
    texto = caminho.read_text(encoding="utf-8")
    inicio = texto.index(f"class {classe}")
    corpo = texto[inicio:]
    fim = corpo.find("\n\n\nclass ")
    return set(CAMPO.findall(corpo if fim == -1 else corpo[:fim]))


def atributos_usados(caminho: Path, variavel: str) -> Set[str]:
    texto = caminho.read_text(encoding="utf-8")
    return set(re.findall(rf"\b{variavel}\.([a-z_][a-z0-9_]*)", texto))


def conferir() -> List[str]:
    problemas: List[str] = []
    for template, variavel, modelo, classe in CONTRATOS:
        caminho_template = PLUGIN / template
        caminho_modelo = PLUGIN / modelo
        if not caminho_template.exists() or not caminho_modelo.exists():
            problemas.append(f"{template} ou {modelo} não existe mais; atualize a tabela")
            continue
        declarados = campos_do_modelo(caminho_modelo, classe)
        usados = atributos_usados(caminho_template, variavel)
        ausentes = sorted(usados - declarados)
        if ausentes:
            problemas.append(
                f"{template} usa {variavel}.{{{', '.join(ausentes)}}}, "
                f"que {classe} não declara")
        print(f"  {template:<34} {len(usados)} atributo(s) usado(s), "
              f"{len(declarados)} declarado(s) em {classe}")
    return problemas


if __name__ == "__main__":
    falhas = conferir()
    for falha in falhas:
        print(f"FAIL: {falha}")
    sys.exit(1 if falhas else 0)
