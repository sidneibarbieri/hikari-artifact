# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Extrai do índice os conjuntos de eventos que nenhum desafio carrega.

O índice é reconstruído a partir dos arquivos de log dos desafios ativos. Um
conjunto que entrou no índice por outro caminho não tem arquivo que o traga de
volta: ele desaparece na primeira reconstrução, junto com os desafios que
dependiam dele. Este exportador transforma esse conjunto em arquivo de novo.

O que sai daqui é a mesma forma que a biblioteca importa: uma lista de eventos
por arquivo, um arquivo por conjunto.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, Iterator, List

import requests

CAMPO_DO_CONJUNTO = "event.dataset.keyword"
TAMANHO_DA_PAGINA = 2000
LIMITE_DE_CONJUNTOS = 200

# Um nome de conjunto vem do QRadar e traz espaço, parêntese e acento. O nome do
# arquivo precisa atravessar sistema de arquivos, ZIP e URL sem surpresa.
INDESEJADOS = re.compile(r"[^A-Za-z0-9]+")
TAMANHO_DA_MARCA = 8


def _apelido(conjunto: str) -> str:
    return INDESEJADOS.sub("-", conjunto).strip("-").lower()[:80]


def nomes_de_arquivo(conjuntos: Iterable[str]) -> Dict[str, str]:
    """Um nome de arquivo por conjunto, garantidamente distintos.

    O QRadar nomeia duas ofensas com a mesma frase e um hífen de diferença. A
    limpeza que tira o hífen faz as duas caírem no mesmo arquivo, e a segunda
    apaga a primeira sem erro nenhum. Quando isso acontece, os nomes envolvidos
    recebem a marca do nome original, que é o que de fato os distingue.
    """
    por_apelido: Dict[str, List[str]] = {}
    for conjunto in conjuntos:
        por_apelido.setdefault(_apelido(conjunto), []).append(conjunto)

    nomes = {}
    for apelido, iguais in por_apelido.items():
        for conjunto in iguais:
            if len(iguais) == 1:
                nomes[conjunto] = f"{apelido}.json"
                continue
            marca = hashlib.sha256(conjunto.encode("utf-8")).hexdigest()[:TAMANHO_DA_MARCA]
            nomes[conjunto] = f"{apelido}-{marca}.json"

    distintos = set(nomes.values())
    if len(distintos) != len(nomes):
        raise RuntimeError("Dois conjuntos ainda disputam o mesmo arquivo")
    return nomes


class Indice:
    """Leitura paginada de um índice do Elasticsearch."""

    def __init__(self, url: str) -> None:
        self.url = url.rstrip("/")

    def _buscar(self, corpo: Dict) -> Dict:
        resposta = requests.post(f"{self.url}/_search", json=corpo, timeout=180)
        resposta.raise_for_status()
        return resposta.json()

    def conjuntos(self) -> Dict[str, int]:
        resposta = self._buscar({"size": 0, "aggs": {"conjuntos": {
            "terms": {"field": CAMPO_DO_CONJUNTO, "size": LIMITE_DE_CONJUNTOS}}}})
        baldes = resposta["aggregations"]["conjuntos"]["buckets"]
        return {balde["key"]: balde["doc_count"] for balde in baldes}

    def eventos(self, conjunto: str) -> Iterator[Dict]:
        corpo = {"size": TAMANHO_DA_PAGINA,
                 "query": {"term": {CAMPO_DO_CONJUNTO: conjunto}},
                 "sort": [{"_doc": "asc"}]}
        while True:
            pagina = self._buscar(corpo)["hits"]["hits"]
            if not pagina:
                return
            yield from (acerto["_source"] for acerto in pagina)
            corpo["search_after"] = pagina[-1]["sort"]


def exportar(indice: Indice, destino: Path, dispensados: List[str]) -> Dict[str, int]:
    declarados = {conjunto: quantos for conjunto, quantos in indice.conjuntos().items()
                  if conjunto not in dispensados}
    nomes = nomes_de_arquivo(declarados)

    destino.mkdir(parents=True, exist_ok=True)
    salvos = {}
    for conjunto, quantos in sorted(declarados.items()):
        eventos = list(indice.eventos(conjunto))
        if len(eventos) != quantos:
            raise RuntimeError(
                f"O conjunto {conjunto!r} tem {quantos} eventos no índice e "
                f"{len(eventos)} foram lidos. Exportação incompleta não salva.")
        (destino / nomes[conjunto]).write_text(
            json.dumps(eventos, ensure_ascii=False), encoding="utf-8")
        salvos[conjunto] = len(eventos)
    return salvos


def executar() -> int:
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--indice", required=True)
    argumentos.add_argument("--destino", required=True, type=Path)
    argumentos.add_argument("--dispensar", nargs="*", default=[],
                            help="conjuntos que já vêm de arquivo de desafio")
    opcoes = argumentos.parse_args()

    salvos = exportar(Indice(opcoes.indice), opcoes.destino, opcoes.dispensar)
    for conjunto, quantos in salvos.items():
        print(f"  {quantos:7d}  {conjunto}")
    print(f"{len(salvos)} conjunto(s), {sum(salvos.values())} evento(s) "
          f"em {opcoes.destino}")
    return 0


if __name__ == "__main__":
    sys.exit(executar())
