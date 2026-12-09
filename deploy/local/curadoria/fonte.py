# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""De onde a conferência lê os eventos: do arquivo bruto ou do índice.

Conferir contra o arquivo responde se a resposta existe nos dados de origem.
Conferir contra o índice responde se ela existe onde o competidor procura — e
só a segunda pergunta é a que a competição faz.

As duas fontes devolvem a mesma coisa, uma lista de eventos em ordem
cronológica, para que o resolvedor não saiba de onde vieram.
"""

import json
from pathlib import Path
from typing import Dict, List

import requests

import sys
from pathlib import Path as _Caminho

sys.path.insert(0, str(_Caminho(__file__).parent))

from telemetria import ordenar_por_origem

# O QRadar exporta do evento mais recente para o mais antigo. O índice guarda a
# ordem cronológica, porque é ela que a importação grava. Um gabarito de
# "primeiro" apontaria para eventos opostos conforme a fonte, então as duas
# fontes ordenam pela mesma regra que a importação usa.
CAMPO_DE_ORDEM = "@timestamp"

ARQUIVO_DO_CONJUNTO = {
    "eap": "dataset-eap.json", "ips": "dataset-ips.json", "utm": "dataset-utm.json",
    "alsd": "dataset-alsd.json", "linuxOS": "datset-linuxOS.json",
    "bloodhoundv2": "dataset-bloodhoundv2.json", "edr": "dataset-edr.json",
    "rbmws": "dataset-rbmws.json",
}

# Cada fase da cadeia nasce de um conjunto exportado. O gabarito nomeia o
# conjunto; o índice guarda a fase.
FASE_DO_CONJUNTO = {
    "eap": "portal", "ips": "varredura", "alsd": "perimetro", "utm": "saida",
    "linuxOS": "execucao", "bloodhoundv2": "diretorio", "edr": "evasao",
    "rbmws": "impacto",
}

LIMITE_DE_PAGINA = 5000


class Arquivos:
    """Os eventos como o exportador os entregou, antes de qualquer importação."""

    def __init__(self, pasta: Path) -> None:
        self.pasta = pasta

    def registros(self, conjunto: str) -> List[Dict]:
        caminho = self.pasta / ARQUIVO_DO_CONJUNTO[conjunto]
        with open(caminho, encoding="utf-8", errors="replace") as arquivo:
            conteudo = json.load(arquivo)
        eventos = (conteudo if isinstance(conteudo, list)
                   else next(valor for valor in conteudo.values() if isinstance(valor, list)))
        return ordenar_por_origem(eventos)


class Indice:
    """Os eventos como o competidor os encontra, já indexados e datados."""

    def __init__(self, url: str) -> None:
        self.url = url.rstrip("/")

    def registros(self, conjunto: str) -> List[Dict]:
        fase = FASE_DO_CONJUNTO[conjunto]
        corpo = {"size": LIMITE_DE_PAGINA,
                 "query": {"term": {"event.dataset.keyword": fase}},
                 "sort": [{CAMPO_DE_ORDEM: "asc"}, {"_doc": "asc"}]}
        eventos: List[Dict] = []
        while True:
            resposta = requests.post(f"{self.url}/_search", json=corpo, timeout=120)
            resposta.raise_for_status()
            pagina = resposta.json()["hits"]["hits"]
            if not pagina:
                return eventos
            eventos.extend(acerto["_source"] for acerto in pagina)
            corpo["search_after"] = pagina[-1]["sort"]
