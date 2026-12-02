"""Mede se a plataforma aguenta a chegada de uma competição inteira.

Simula competidores concorrentes percorrendo as telas que todos abrem ao mesmo
tempo — a página inicial, o placar ao vivo e o guia — e as consultas de caça
que o SIEM recebe. Só leitura: nada é criado, nada é escrito.
"""

import argparse
import json
import statistics
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Tuple

CONSULTAS_DE_CACA = [
    {"bool": {"filter": [{"term": {"event.dataset.keyword": "auth"}},
                         {"term": {"event.outcome.keyword": "failure"}}]}},
    {"term": {"destination.port": 445}},
    {"term": {"source.ip": "198.18.0.0/16"}},
    {"wildcard": {"message": "*varredura*"}},
    {"term": {"event.dataset.keyword": "edr"}},
]


def cronometrar(funcao) -> Tuple[float, bool]:
    inicio = time.monotonic()
    try:
        funcao()
        return time.monotonic() - inicio, True
    except Exception:
        return time.monotonic() - inicio, False


def abrir(url: str) -> None:
    requisicao = urllib.request.Request(url, headers={"User-Agent": "hikari-carga"})
    with urllib.request.urlopen(requisicao, timeout=30) as resposta:
        resposta.read()


def consultar(url_indice: str, consulta: Dict) -> None:
    corpo = json.dumps({"size": 20, "track_total_hits": True, "query": consulta}).encode()
    requisicao = urllib.request.Request(f"{url_indice}/_search", data=corpo,
                                        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(requisicao, timeout=30) as resposta:
        resposta.read()


def relatar(rotulo: str, medidas: List[Tuple[float, bool]]) -> bool:
    tempos = sorted(t for t, ok in medidas if ok)
    falhas = sum(1 for _, ok in medidas if not ok)
    if not tempos:
        print(f"  {rotulo}: TODAS as {len(medidas)} requisições falharam")
        return False
    p50 = statistics.median(tempos)
    p95 = tempos[min(int(len(tempos) * 0.95), len(tempos) - 1)]
    print(f"  {rotulo:<28} n={len(medidas):<5} falhas={falhas:<4} "
          f"p50={p50*1000:6.0f}ms  p95={p95*1000:6.0f}ms  máx={tempos[-1]*1000:6.0f}ms")
    return falhas == 0


def executar(base: str, indice: str, competidores: int, rodadas: int) -> None:
    telas = [f"{base}/", f"{base}/hikari/live", f"{base}/hikari/guide"]
    tudo_bem = True

    print(f"== {competidores} competidores simultâneos, {rodadas} rodada(s) ==")
    for rotulo, alvo in [("página inicial", telas[0]), ("placar ao vivo", telas[1]),
                         ("como participar", telas[2])]:
        with ThreadPoolExecutor(max_workers=competidores) as piscina:
            medidas = list(piscina.map(
                lambda _: cronometrar(lambda: abrir(alvo)),
                range(competidores * rodadas)))
        tudo_bem &= relatar(rotulo, medidas)

    print(f"\n== consultas de caça no SIEM, {competidores} simultâneas ==")
    with ThreadPoolExecutor(max_workers=competidores) as piscina:
        medidas = list(piscina.map(
            lambda i: cronometrar(
                lambda: consultar(indice, CONSULTAS_DE_CACA[i % len(CONSULTAS_DE_CACA)])),
            range(competidores * rodadas)))
    tudo_bem &= relatar("busca no índice", medidas)

    print()
    print("  RESULTADO: " + ("sem falhas" if tudo_bem else "HOUVE FALHAS"))
    raise SystemExit(0 if tudo_bem else 1)


if __name__ == "__main__":
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("--base", default="http://localhost:8000")
    analisador.add_argument("--indice", default="http://elasticsearch:9200/competition1")
    analisador.add_argument("--competidores", type=int, default=100)
    analisador.add_argument("--rodadas", type=int, default=3)
    argumentos = analisador.parse_args()
    executar(argumentos.base, argumentos.indice, argumentos.competidores, argumentos.rodadas)
