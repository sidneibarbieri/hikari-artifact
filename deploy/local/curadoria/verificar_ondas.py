# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Confere a mecânica de ondas de um pacote: alcance e evidência sem duplicação.

As respostas vêm do grafo de pré-requisitos e dos arquivos declarados, não de
convenção de nome. O construtor nomeia os arquivos pela fase e o exportador
pelo desafio que os carrega; o verificador precisa aceitar os dois.

Toda fase é alcançável? Um portão que ninguém cumpre tranca o resto da prova,
e isso não aparece em nenhuma conferência de resposta. Um portão que dependa,
direta ou indiretamente, da fase que ele mesmo libera também nunca abre, então
a mesma pergunta cobre o impasse.

Cada arquivo de evidência entra uma vez só? A importação cria uma onda por
desafio que declara o arquivo. Dois desafios com o mesmo arquivo injetam os
mesmos eventos duas vezes, e toda resposta de contagem passa a estar errada.
"""

import argparse
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Dict, List, Set


def carregar(pacote: Path) -> List[Dict]:
    with zipfile.ZipFile(pacote) as arquivo:
        return json.loads(arquivo.read("manifest.json"))["challenges"]


def rodadas_ate_abrir(desafios: List[Dict]) -> Dict[str, int]:
    """Em que rodada cada desafio se torna alcançável, resolvendo tudo que abre.

    A rodada zero é o que nasce aberto. Um desafio que nunca aparece aqui está
    fora do alcance de qualquer equipe.
    """
    pendentes = {entrada["key"]: set(entrada["prerequisites"]) for entrada in desafios}
    alcancados: Dict[str, int] = {}
    resolvidos: Set[str] = set()
    rodada = 0
    while True:
        abertos = [chave for chave, requisitos in pendentes.items()
                   if requisitos <= resolvidos]
        if not abertos:
            return alcancados
        for chave in abertos:
            alcancados[chave] = rodada
            del pendentes[chave]
        resolvidos.update(abertos)
        rodada += 1


def conferir(desafios: List[Dict]) -> List[str]:
    """As reprovações encontradas, uma linha cada."""
    reprovacoes = []

    inalcancaveis = sorted({entrada["key"] for entrada in desafios}
                           - set(rodadas_ate_abrir(desafios)))
    if inalcancaveis:
        reprovacoes.append(f"desafios fora do alcance: {', '.join(inalcancaveis)}")

    portadores = Counter(entrada["log_file"] for entrada in desafios if entrada["log_file"])
    repetidos = sorted(arquivo for arquivo, quantos in portadores.items() if quantos > 1)
    if repetidos:
        reprovacoes.append(f"evidência declarada por mais de um desafio: {', '.join(repetidos)}")

    return reprovacoes


def relatar(desafios: List[Dict]) -> int:
    alcancados = rodadas_ate_abrir(desafios)
    por_rodada = Counter(alcancados.values())
    acumulado = 0
    for rodada in sorted(por_rodada):
        acumulado += por_rodada[rodada]
        print(f"  rodada {rodada}: abrem {por_rodada[rodada]:3d} desafios "
              f"(acumulado {acumulado:3d})")

    portoes = sum(1 for entrada in desafios if entrada["log_file"])
    rodadas = max(alcancados.values()) + 1 if alcancados else 0
    print(f"  {portoes} portões de onda, {len(desafios)} desafios, {rodadas} rodadas")

    reprovacoes = conferir(desafios)
    for linha in reprovacoes:
        print(f"  REPROVA: {linha}")
    return 1 if reprovacoes else 0


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--pacote", required=True, type=Path)
    sys.exit(relatar(carregar(argumentos.parse_args().pacote)))
