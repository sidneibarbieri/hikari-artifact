# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Monta o arquivo de depósito do Hikari para o registro de programa de computador no INPI.

O INPI recebe só o resumo hash; o arquivo fica com o titular e precisa ser
reproduzível. Por isso o pacote sai de uma marcação do Git, nunca da árvore de
trabalho, e duas montagens da mesma marcação dão o mesmo resumo.

Entra o código próprio e, à parte, a obra derivada do CTFd: o tema Hikari e os
arquivos do núcleo listados em `alterados-do-ctfd-3.7.3.txt`. Ficam de fora os
dados de competição, o conteúdo dos desafios e as fontes tipográficas de terceiros.

Uso:  python3 deploy/registro/montar_pacote_inpi.py v1.2.0 --saida ~/registro-inpi
"""

import argparse
import csv
import hashlib
import subprocess
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import List

RAIZ = Path(__file__).resolve().parents[2]
ALTERADOS_DO_CTFD = Path(__file__).resolve().parent / "alterados-do-ctfd-3.7.3.txt"

OBRA_PROPRIA = [
    "ctfd/CTFd/plugins/hikari_plugin",
    "ctfd/CTFd/plugins/hikari_challenge",
    "ctfd/CTFd/utils/identifiers.py",
    "ctfd/build_image.sh",
    "deploy",
    "docs",
    "Makefile",
    "README.md",
    "CHANGELOG.md",
    "SECURITY.md",
    "LICENSE",
    "NOTICE",
]
TEMA_DERIVADO = "ctfd/CTFd/themes/hikari-theme"
FORA_DO_DEPOSITO = [
    "deploy/local/salvaguardas",
    # Conteúdo dos desafios: enunciados, respostas e lições por desafio, em parte
    # escritos por colaboradores. É obra de outra natureza e fica fora do programa.
    "deploy/local/curadoria/plantao_soc.py",
    "deploy/local/curadoria/exportacao_de_credenciais.py",
    "deploy/local/curadoria/licoes_de_credenciais.py",
    "deploy/local/curadoria/conferencias_originais.py",
    "deploy/local/curadoria/correcoes.py",
    "deploy/local/curadoria/alinhar_dicas.py",
    "*.woff",
    "*.woff2",
    "*.ttf",
    "*.zip",
    "*.tar.gz",
]


@dataclass(frozen=True)
class Pacote:
    marcacao: str
    arquivo: Path
    resumo_sha512: str
    arquivos: int


def arquivos_alterados_do_ctfd() -> List[str]:
    linhas = ALTERADOS_DO_CTFD.read_text(encoding="utf-8").splitlines()
    return [linha for linha in linhas if linha and not linha.startswith("#")]


def caminhos_do_deposito() -> List[str]:
    exclusoes = [f":(exclude,glob)**/{padrao}" if "*" in padrao else f":(exclude){padrao}"
                 for padrao in FORA_DO_DEPOSITO]
    return OBRA_PROPRIA + [TEMA_DERIVADO] + arquivos_alterados_do_ctfd() + exclusoes


def arquivar(marcacao: str, destino: Path) -> None:
    subprocess.run(["git", "-C", str(RAIZ), "rev-parse", "--verify", f"refs/tags/{marcacao}"],
                   check=True, capture_output=True)
    prefixo = f"hikari-{marcacao}/"
    subprocess.run(["git", "-C", str(RAIZ), "archive", "--format=zip", f"--prefix={prefixo}",
                    "-o", str(destino), marcacao, "--", *caminhos_do_deposito()], check=True)


def resumo_sha512(arquivo: Path) -> str:
    resumo = hashlib.sha512()
    with arquivo.open("rb") as conteudo:
        for bloco in iter(lambda: conteudo.read(1 << 20), b""):
            resumo.update(bloco)
    return resumo.hexdigest()


def natureza(caminho: str, alterados: List[str]) -> str:
    if caminho.startswith(TEMA_DERIVADO) or caminho in alterados:
        return "derivada do CTFd 3.7.3 (Apache 2.0)"
    return "própria"


def escrever_manifesto(pacote: zipfile.ZipFile, prefixo: str, destino: Path) -> int:
    alterados = set(arquivos_alterados_do_ctfd())
    entradas = [item for item in pacote.infolist() if not item.is_dir()]
    with destino.open("w", newline="", encoding="utf-8") as saida:
        tabela = csv.writer(saida, delimiter="\t")
        tabela.writerow(["arquivo", "natureza", "sha256"])
        for item in entradas:
            caminho = item.filename.removeprefix(prefixo)
            tabela.writerow([caminho, natureza(caminho, alterados),
                             hashlib.sha256(pacote.read(item)).hexdigest()])
    return len(entradas)


def montar(marcacao: str, pasta: Path) -> Pacote:
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / f"hikari-{marcacao}-codigo-fonte.zip"
    arquivar(marcacao, arquivo)
    with zipfile.ZipFile(arquivo) as pacote:
        quantidade = escrever_manifesto(pacote, f"hikari-{marcacao}/", pasta / "manifesto.tsv")
    resumo = resumo_sha512(arquivo)
    (pasta / "resumo-sha512.txt").write_text(f"{resumo}  {arquivo.name}\n", encoding="utf-8")
    return Pacote(marcacao, arquivo, resumo, quantidade)


def main() -> None:
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("marcacao", help="marcação do Git a depositar, por exemplo v1.2.0")
    analisador.add_argument("--saida", type=Path, required=True)
    argumentos = analisador.parse_args()
    pacote = montar(argumentos.marcacao, argumentos.saida.expanduser())
    print(f"{pacote.arquivo} — {pacote.arquivos} arquivos")
    print(f"SHA-512 {pacote.resumo_sha512}")


if __name__ == "__main__":
    main()
