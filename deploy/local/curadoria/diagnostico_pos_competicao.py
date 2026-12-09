# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Encontra desafios mal especificados a partir do que a competição registrou.

Um desafio bem escrito é resolvido em poucas tentativas por quem sabe procurar.
Um desafio cuja resposta não corresponde ao que o enunciado pede não é resolvido
por raciocínio: é resolvido por insistência, e a insistência fica no log.

No RESEG 2026 essa relação foi exata. Os seis desafios acima de trinta
tentativas médias eram os seis defeituosos — três descobertos durante a prova,
pelas reclamações das equipes, e três que ninguém notou e que este diagnóstico
encontra sozinho. Nenhum desafio abaixo do limiar tinha defeito.

O limiar não é mágico: é a distância entre o custo típico (4,7 tentativas) e o
custo dos defeituosos (34 a 68). Quem rodar isto em outra edição deve olhar a
distribuição antes de confiar no número.
"""

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Dict, List


LIMIAR_DE_SUSPEITA = 30.0


def ler(caminho: Path) -> List[dict]:
    return [json.loads(linha) for linha in caminho.read_text(encoding="utf-8").splitlines()
            if linha.strip()]


def tentativas_por_desafio(submissoes: List[dict]) -> Dict[int, List[int]]:
    """Quantas tentativas cada equipe gastou até acertar cada desafio."""
    por_equipe_e_desafio = defaultdict(list)
    for submissao in submissoes:
        por_equipe_e_desafio[(submissao["equipe_id"], submissao["desafio_id"])].append(submissao)

    custos = defaultdict(list)
    for (_, desafio_id), lista in por_equipe_e_desafio.items():
        lista.sort(key=lambda s: s["em"])
        if not any(s["tipo"] == "correct" for s in lista):
            continue
        erros = sum(1 for s in lista if s["tipo"] == "incorrect")
        custos[desafio_id].append(erros + 1)
    return custos


def relatar(pasta: Path) -> int:
    desafios = {d["id"]: d for d in ler(pasta / "desafios.jsonl")}
    custos = tentativas_por_desafio(ler(pasta / "submissoes.jsonl"))

    medias = {desafio_id: statistics.mean(v) for desafio_id, v in custos.items()}
    if not medias:
        print("  nenhum desafio foi resolvido; não há o que diagnosticar")
        return 0

    tipica = statistics.median(medias.values())
    print(f"  desafios resolvidos ao menos uma vez: {len(medias)} de {len(desafios)}")
    print(f"  custo típico (mediana): {tipica:.1f} tentativas")
    print(f"  limiar de suspeita: {LIMIAR_DE_SUSPEITA:.0f} tentativas\n")

    suspeitos = sorted(
        ((desafio_id, media) for desafio_id, media in medias.items()
         if media >= LIMIAR_DE_SUSPEITA),
        key=lambda par: -par[1])

    if suspeitos:
        print(f"  SUSPEITOS DE ESPECIFICAÇÃO DEFEITUOSA: {len(suspeitos)}")
        for desafio_id, media in suspeitos:
            desafio = desafios[desafio_id]
            print(f"    {media:6.1f} tentativas  {desafio['valor']:>3}pts  "
                  f"{desafio['nome'][:40]:<42} ({len(custos[desafio_id])} equipes)")
    else:
        print("  nenhum desafio acima do limiar")

    print("\n  DIFICULDADE DECLARADA vs MEDIDA")
    por_valor = defaultdict(list)
    for desafio_id, media in medias.items():
        por_valor[desafios[desafio_id]["valor"]].append(media)
    for valor in sorted(por_valor):
        amostra = por_valor[valor]
        # A mediana ignora os defeituosos, que distorcem a média do grupo.
        print(f"    {valor:>3} pontos: {len(amostra):>3} desafios, "
              f"mediana {statistics.median(amostra):.1f} tentativas")

    limpos = {v: statistics.median([m for m in por_valor[v] if m < LIMIAR_DE_SUSPEITA] or [0])
              for v in sorted(por_valor)}
    ordenado = [limpos[v] for v in sorted(limpos)]
    if ordenado == sorted(ordenado):
        print("    -> a etiqueta acompanha o custo real")
    else:
        print("    -> A ETIQUETA NÃO ACOMPANHA O CUSTO REAL: desafios que valem mais "
              "custam menos que os que valem menos")

    print("\n  DESAFIOS RESOLVIDOS NA PRIMEIRA TENTATIVA POR TODAS AS EQUIPES")
    triviais = [(desafios[i]["nome"], desafios[i]["valor"])
                for i, v in custos.items() if max(v) == 1 and len(v) >= 3]
    print(f"    {len(triviais)} desafios — candidatos a subir de dificuldade ou sair")
    for nome, valor in sorted(triviais, key=lambda p: -p[1])[:8]:
        print(f"      {valor:>3}pts  {nome}")

    return len(suspeitos)


if __name__ == "__main__":
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("--dados", default=".", help="pasta com os .jsonl exportados")
    argumentos = analisador.parse_args()
    relatar(Path(argumentos.dados))
