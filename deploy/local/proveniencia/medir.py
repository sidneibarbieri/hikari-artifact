# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Mede quanto do código próprio desta obra existe no repositório de outro projeto.

Uma declaração de proveniência só vale se qualquer pessoa puder refazê-la. Este
script é essa refeição: compara linha a linha o código próprio desta obra com o
de um repositório anterior e separa o que só existia lá do que os dois têm por
descenderem do mesmo CTFd.

Linha é a unidade porque é o que um revisor compara. Duas classes de linha
casam por acaso e ficam de fora: as curtas demais — fechamento de tag, chave
solta — e as idiomáticas, que aparecem em muitos arquivos desta obra, como
`set -euo pipefail` ou `if __name__ == "__main__":`. Fica de fora também a
sintaxe declarativa pura — uma chave de YAML sozinha, uma declaração de CSS —,
que se repete por ser a gramática do formato. Contar qualquer uma delas como
herança inflaria a medição tanto quanto ignorar herança real a esvaziaria.

Uso:

    python3 deploy/local/proveniencia/medir.py --anterior /caminho/do/outro/repositorio
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable, List, Set

from pydantic import BaseModel

TAMANHO_MINIMO_DA_LINHA = 12
# Uma linha presente em mais arquivos desta obra do que isto é idioma da
# linguagem ou do projeto, não trecho trazido de outro lugar.
ARQUIVOS_MAXIMOS_POR_LINHA_DISTINTIVA = 2
CHAVE_DE_YAML_SOZINHA = re.compile(r"^[\w.-]+:\s*[\w.-]*$")
DECLARACAO_DE_CSS = re.compile(r"^[\w-]+\s*:\s*[^{};]+;$")
EXTENSOES_DE_CODIGO = {".py", ".html", ".js", ".css", ".sh", ".conf", ".yml", ".yaml"}
PASTAS_IGNORADAS = {"__pycache__", "venv", "node_modules", "artifacts", "salvaguardas"}

AREAS_PROPRIAS = ["ctfd/CTFd/plugins/hikari_plugin", "ctfd/CTFd/plugins/hikari_challenge",
                  "ctfd/CTFd/themes/hikari-theme", "deploy"]
AREAS_DO_CTFD = ["ctfd/CTFd/themes/core", "ctfd/CTFd/themes/core-beta", "ctfd/CTFd/themes/admin",
                 "ctfd/CTFd/plugins/challenges", "ctfd/CTFd/plugins/dynamic_challenges",
                 "ctfd/CTFd/forms", "ctfd/CTFd/admin", "ctfd/CTFd/models"]
AREAS_DO_ANTERIOR = ["CTFd-HIKARI/CTFd/plugins/hikari-plugin",
                     "CTFd-HIKARI/CTFd/plugins/hikari_challenge",
                     "lab/docker", "simulations", "setup.sh"]


class ArquivoMedido(BaseModel):
    arquivo: str
    linhas: int
    so_do_anterior: int


class Medicao(BaseModel):
    arquivos: int
    linhas: int
    so_do_anterior: int
    herdados: List[ArquivoMedido]


def arquivos_de_codigo(raiz: Path, areas: Iterable[str]) -> Iterable[Path]:
    for area in areas:
        caminho = raiz / area
        candidatos = [caminho] if caminho.is_file() else caminho.rglob("*")
        for arquivo in candidatos:
            if (arquivo.is_file() and arquivo.suffix in EXTENSOES_DE_CODIGO
                    and not PASTAS_IGNORADAS.intersection(arquivo.parts)):
                yield arquivo


def e_sintaxe_do_formato(linha: str) -> bool:
    return bool(CHAVE_DE_YAML_SOZINHA.match(linha) or DECLARACAO_DE_CSS.match(linha))


def linhas_significativas(arquivo: Path) -> List[str]:
    texto = arquivo.read_text(encoding="utf-8", errors="replace")
    return [linha.strip() for linha in texto.splitlines()
            if len(linha.strip()) >= TAMANHO_MINIMO_DA_LINHA
            and not e_sintaxe_do_formato(linha.strip())]


def corpus(raiz: Path, areas: Iterable[str]) -> Set[str]:
    return {linha for arquivo in arquivos_de_codigo(raiz, areas)
            for linha in linhas_significativas(arquivo)}


def idiomaticas(obra: Path) -> Set[str]:
    """As linhas repetidas em muitos arquivos desta obra."""
    presenca = Counter(linha for arquivo in arquivos_de_codigo(obra, AREAS_PROPRIAS)
                       for linha in set(linhas_significativas(arquivo)))
    return {linha for linha, arquivos in presenca.items()
            if arquivos > ARQUIVOS_MAXIMOS_POR_LINHA_DISTINTIVA}


def medir(obra: Path, anterior: Path) -> Medicao:
    do_anterior = (corpus(anterior, AREAS_DO_ANTERIOR) - corpus(obra, AREAS_DO_CTFD)
                   - idiomaticas(obra))
    medidos = []
    for arquivo in arquivos_de_codigo(obra, AREAS_PROPRIAS):
        linhas = linhas_significativas(arquivo)
        if linhas:
            medidos.append(ArquivoMedido(
                arquivo=str(arquivo.relative_to(obra)), linhas=len(linhas),
                so_do_anterior=sum(1 for linha in linhas if linha in do_anterior)))
    return Medicao(arquivos=len(medidos),
                   linhas=sum(item.linhas for item in medidos),
                   so_do_anterior=sum(item.so_do_anterior for item in medidos),
                   herdados=sorted((item for item in medidos if item.so_do_anterior),
                                   key=lambda item: -item.so_do_anterior))


def executar() -> int:
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--anterior", required=True, type=Path)
    argumentos.add_argument("--obra", type=Path, default=Path(__file__).resolve().parents[3])
    argumentos.add_argument("--json", action="store_true")
    opcoes = argumentos.parse_args()

    medicao = medir(opcoes.obra, opcoes.anterior)
    if opcoes.json:
        print(json.dumps(medicao.dict(), ensure_ascii=False, indent=1))
        return 0
    print(f"{medicao.arquivos} arquivos próprios, {medicao.linhas} linhas significativas")
    print(f"{medicao.so_do_anterior} linhas existem só no repositório anterior "
          f"({medicao.so_do_anterior / medicao.linhas:.2%})")
    for item in medicao.herdados:
        print(f"  {item.so_do_anterior:4d} de {item.linhas:<4d} {item.arquivo}")
    return 0


if __name__ == "__main__":
    sys.exit(executar())
