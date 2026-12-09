# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Monta o cenário em dois índices descartáveis: a largada e o acervo inteiro.

A verificação de solubilidade precisa ver o que o competidor verá na largada e
depois de todas as ondas. Ler isso do índice da competição tornava o resultado
dependente do estado da instalação: numa cópia em que a largada já estava
injetada e as ondas ainda constavam como fechadas, somar o índice da competição
às ondas contava a largada duas vezes, e três desafios de contagem reprovaram
com exatamente o dobro da flag. Os dois índices aqui nascem só dos arquivos de
onda, e o índice da competição nunca é lido nem escrito.
"""

import json
import os
import urllib.error
import urllib.request
from typing import Dict, List

ELASTICSEARCH = os.environ.get("ES_URL", "http://elasticsearch:9200")
INDICE_DE_REFERENCIA = os.environ.get("INDICE", "competition1")
LARGADA = os.environ.get("LARGADA", "validacao-largada")
COMPLETO = os.environ.get("COMPLETO", "validacao-completo")
LINHAS_POR_LOTE = 40000


def chamar(metodo: str, caminho: str, corpo=None, tipo="application/json"):
    dados = corpo.encode() if isinstance(corpo, str) else corpo
    requisicao = urllib.request.Request(f"{ELASTICSEARCH}{caminho}", data=dados,
                                        method=metodo, headers={"Content-Type": tipo})
    return json.load(urllib.request.urlopen(requisicao))


def existe(indice: str) -> bool:
    requisicao = urllib.request.Request(f"{ELASTICSEARCH}/{indice}", method="HEAD")
    try:
        urllib.request.urlopen(requisicao)
    except urllib.error.HTTPError as erro:
        if erro.code == 404:
            return False
        raise
    return True


def recriar(indice: str, mapeamento: Dict) -> None:
    if existe(indice):
        chamar("DELETE", f"/{indice}")
    chamar("PUT", f"/{indice}",
           json.dumps({"mappings": mapeamento, "settings": {"number_of_replicas": 0}}))


def enviar(indice: str, registros: List[Dict]) -> None:
    for inicio in range(0, len(registros), LINHAS_POR_LOTE // 2):
        lote = registros[inicio:inicio + LINHAS_POR_LOTE // 2]
        linhas = [linha for registro in lote for linha in ('{"index":{}}', json.dumps(registro))]
        chamar("POST", f"/{indice}/_bulk", "\n".join(linhas) + "\n", "application/x-ndjson")


def abre_na_largada(desafio) -> bool:
    return desafio.state == "visible" and not (desafio.requirements or {}).get("prerequisites")


def main() -> None:
    from CTFd import create_app

    aplicacao = create_app()
    with aplicacao.app_context():
        from CTFd.plugins.hikari_plugin import hikari_models

        mapeamento = chamar("GET", f"/{INDICE_DE_REFERENCIA}/_mapping")[INDICE_DE_REFERENCIA]["mappings"]
        recriar(LARGADA, mapeamento)
        recriar(COMPLETO, mapeamento)
        pasta = aplicacao.config.get("UPLOAD_FOLDER", "/var/uploads")
        ondas = hikari_models.DesafioHikariModelo.query.filter(
            hikari_models.DesafioHikariModelo.log_filename.isnot(None)).all()
        for onda in ondas:
            arquivo = hikari_models.HikariFiles.query.filter_by(filename=onda.log_filename).one()
            with open(os.path.join(pasta, arquivo.location), encoding="utf-8") as fonte:
                registros = json.load(fonte)
            destinos = [LARGADA, COMPLETO] if abre_na_largada(onda) else [COMPLETO]
            for destino in destinos:
                enviar(destino, registros)
            momento = "largada" if abre_na_largada(onda) else "onda"
            print(f"  {onda.name:<52} {len(registros):>7} eventos  ({momento})")

        for indice in (LARGADA, COMPLETO):
            chamar("POST", f"/{indice}/_refresh")
            print(f"  {indice}: {chamar('GET', f'/{indice}/_count')['count']} documentos")


if __name__ == "__main__":
    main()
