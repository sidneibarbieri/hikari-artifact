# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Monta o retrato público do Hikari a partir de uma marcação do repositório privado.

O retrato leva o programa inteiro, executável, e nada do que não pode ser
publicado: os dados das edições, o conteúdo de desafios escrito por
colaboradores, as ferramentas que só curam essas edições, o roteiro de operação
dos eventos e o histórico de commits. A licença segue a mesma.

Uso:  python3 deploy/publicacao/montar_artefato_publico.py v1.2.2 --saida ~/hikari-artifact
"""

import argparse
import io
import shutil
import subprocess
import tarfile
from pathlib import Path
from typing import List

RAIZ = Path(__file__).resolve().parents[2]
CURADORIA = "deploy/local/curadoria/"

FORA_DO_ARTEFATO = [
    "deploy/local/salvaguardas",
    "cenarios",
    "docs/BRISA-2026.md",
    "docs/CARTAO-DE-OPERACAO.md",
    "docs/ROADMAP.md",
    "deploy/local/scripts/conferir_salvaguarda.sh",
    "deploy/local/tests/verify_solvability.sh",
    "stackhawk.yml",
    "stackhawk-api.yml",
] + [CURADORIA + modulo + ".py" for modulo in (
    # Conteúdo de desafios, em parte escrito por colaboradores.
    "plantao_soc", "exportacao_de_credenciais", "licoes_de_credenciais",
    "conferencias_originais", "correcoes", "alinhar_dicas", "alinhar_categorias",
    "retirar_respostas_dos_enunciados",
    # Gabaritos das edições: publicá-los inutilizaria os cenários em provas futuras.
    "conferencias", "conferencias_cenario", "solubilidade", "verificar_credenciais",
    # Ferramentas que só curam as edições e dependem do conteúdo acima.
    "comentar_pacote", "conferir_curadoria", "conferir_dicas", "conferir_vazamento",
    "determinismo", "estabilidade_temporal", "gerar_pacotes", "licoes",
    "montar_competicao", "resolver_originais_kibana", "resolver_pelo_kibana",
    "verificar", "verificar_cadencia", "verificar_cenario", "verificar_originais",
    "verificar_solubilidade",
)]

AVISO = """> **Retrato público da versão {marcacao}.** Contém o programa inteiro, executável
> e verificável com `make acceptance`. Ficam fora os dados das edições, o
> conteúdo de desafios escrito por colaboradores e as ferramentas que só curam
> essas edições. Todos os direitos reservados. Ensino e pesquisa sem fins
> lucrativos: uso gratuito para quem registrar o uso (aba Issues, "Registro de
> uso não comercial"), citar o software e o artigo (`CITATION.cff`) e manter o
> crédito visível. Uso comercial: só com contrato de licença paga (`LICENSE`).

"""


def extrair(marcacao: str, destino: Path) -> None:
    arquivo = subprocess.run(["git", "-C", str(RAIZ), "archive", "--format=tar", marcacao],
                             check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(arquivo)) as pacote:
        pacote.extractall(destino, filter="data")


def remover_privados(destino: Path) -> List[str]:
    removidos = []
    for caminho in FORA_DO_ARTEFATO:
        alvo = destino / caminho
        if alvo.is_dir():
            shutil.rmtree(alvo)
        else:
            alvo.unlink()
        removidos.append(caminho)
    return removidos


def ajustar_readme(destino: Path, marcacao: str, removidos: List[str]) -> None:
    """Tira do README as linhas que apontam para o que saiu e avisa o que é o retrato."""
    readme = destino / "README.md"
    linhas = readme.read_text(encoding="utf-8").splitlines(keepends=True)
    mantidas = [linha for linha in linhas if not any(f"`{caminho}" in linha for caminho in removidos)]
    titulo, resto = mantidas[0], "".join(mantidas[1:])
    readme.write_text(titulo + "\n" + AVISO.format(marcacao=marcacao) + resto.lstrip("\n"),
                      encoding="utf-8")


def montar(marcacao: str, destino: Path) -> List[str]:
    if destino.exists():
        raise FileExistsError(f"{destino} já existe; o retrato sai sempre numa pasta nova")
    destino.mkdir(parents=True)
    extrair(marcacao, destino)
    removidos = remover_privados(destino)
    ajustar_readme(destino, marcacao, removidos)
    return removidos


def main() -> None:
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("marcacao")
    analisador.add_argument("--saida", type=Path, required=True)
    argumentos = analisador.parse_args()
    removidos = montar(argumentos.marcacao, argumentos.saida.expanduser())
    print(f"retrato de {argumentos.marcacao} em {argumentos.saida}; {len(removidos)} caminhos privados fora")


if __name__ == "__main__":
    main()
