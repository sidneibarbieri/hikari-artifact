# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Mapa da evidência para a entrada do SIEM.

A página mostra onde procurar, nunca o que achar. Ela listava os valores mais
frequentes de IP, processo, ação, porta e país, e no cenário da Ciber Week
Brisanet dezesseis desses valores eram a própria flag de um desafio: a
origem mais frequente respondia um, o processo do topo respondia outro. Por
isso o mapa traz fontes, volumes, período e os campos de cada fonte, e nenhum
valor de campo.

Parte dos registros exportados do QRadar chega com o nome da regra que
disparou no lugar da fonte, e um desses nomes também respondia um desafio.
Só fontes com nome de identificador aparecem uma a uma; as demais entram
juntas, sem nome.
"""

import re
from typing import Any, Dict, Iterator, List, Optional, Tuple
from urllib.parse import quote

import requests
from flask_babel import gettext
from pydantic import BaseModel

from CTFd.plugins.hikari_plugin.settings import settings

CAMPO_DA_FONTE = "event.dataset"

# Campos que toda fonte carrega e que não ajudam a escolher onde procurar.
CAMPOS_DE_SERVICO = {
    "@timestamp",
    "@version",
    "event.dataset",
    "event.id",
    "event.original",
    "tags",
}
PREFIXOS_DE_SERVICO = ("hikari.",)
NOME_DE_FONTE = re.compile(r"^[a-z][a-z0-9_]*$")


class FonteDeEvidencia(BaseModel):
    nome: str
    formato: str
    eventos: int
    campos: List[str]
    kql: str
    agrupada: bool = False


def formato_dos_campos(campos: List[str]) -> str:
    """A exportação do QRadar nomeia colunas com espaço; o ECS nunca."""
    return "QRadar" if any(" " in campo for campo in campos) else "ECS"


class AtalhoDeCaca(BaseModel):
    titulo: str
    descricao: str
    kql: str


# Operadores em maiúsculas: o KQL aceita, e a mesma busca vale como Lucene na
# conferência automática de que todo atalho encontra eventos. Os textos saem no
# idioma de quem abre a página, por isso a lista é montada a cada chamada.
def atalhos_de_caca() -> Tuple[AtalhoDeCaca, ...]:
    return (
        AtalhoDeCaca(
            titulo=gettext("High or critical severity"),
            descricao=gettext("The lines the pipeline marked as priority."),
            # i18n: fora da tela — valores gravados nos eventos
            kql='event.severity_label:("Alta" OR "Crítico")',
        ),
        AtalhoDeCaca(
            titulo=gettext("Denied events"),
            descricao=gettext("Actions the security sources recorded as denied. "
                              "Narrow by source and time."),
            kql="event.outcome:denied",
        ),
        AtalhoDeCaca(
            titulo=gettext("WAF events"),
            descricao=gettext("Requests and blocks seen by the application protection."),
            kql="event.dataset:waf",
        ),
        AtalhoDeCaca(
            titulo=gettext("Firewall traffic"),
            descricao=gettext("Connections allowed and blocked at the network edge."),
            kql="event.dataset:firewall",
        ),
        AtalhoDeCaca(
            titulo=gettext("DNS queries"),
            descricao=gettext("Resolved names. Useful for finding domains an attacker used."),
            kql="event.dataset:dns",
        ),
        AtalhoDeCaca(
            titulo=gettext("Mail"),
            descricao=gettext("Senders, attachments and links that reached the company mailboxes."),
            kql="event.dataset:email",
        ),
    )


class MapaDaEvidencia(BaseModel):
    indice: str
    eventos: int
    primeiro_evento: Optional[str]
    ultimo_evento: Optional[str]
    fontes: List[FonteDeEvidencia]


def construir_mapa_da_evidencia(indice: str = "competition1") -> MapaDaEvidencia:
    mapeamento = requests.get(f"{elastic_url()}/{indice}/_mapping", timeout=10)
    if mapeamento.status_code == 404:
        return mapa_vazio(indice)
    mapeamento.raise_for_status()
    campos = list(campos_do_mapeamento(mapeamento.json()[indice]["mappings"]))

    resposta = requests.post(f"{elastic_url()}/{indice}/_search", json=consulta_do_mapa(campos), timeout=20)
    resposta.raise_for_status()
    return mapa_da_resposta(indice, campos, resposta.json())


def mapa_vazio(indice: str) -> MapaDaEvidencia:
    return MapaDaEvidencia(indice=indice, eventos=0, primeiro_evento=None, ultimo_evento=None, fontes=[])


def elastic_url() -> str:
    return settings().elastic_url.rstrip("/")


def campos_do_mapeamento(mapeamento: Dict[str, Any], prefixo: str = "") -> Iterator[str]:
    """Nomes pontuados das folhas do mapeamento, sem os subcampos .keyword."""
    for nome, definicao in mapeamento.get("properties", {}).items():
        caminho = f"{prefixo}{nome}"
        if "properties" in definicao:
            yield from campos_do_mapeamento(definicao, f"{caminho}.")
        elif campo_de_investigacao(caminho):
            yield caminho


def campo_de_investigacao(campo: str) -> bool:
    return campo not in CAMPOS_DE_SERVICO and not campo.startswith(PREFIXOS_DE_SERVICO)


def consulta_do_mapa(campos: List[str]) -> Dict[str, Any]:
    presenca = {f"campo_{posicao}": {"filter": {"exists": {"field": campo}}} for posicao, campo in enumerate(campos)}
    return {
        "size": 0,
        "track_total_hits": True,
        "aggs": {
            "periodo": {"stats": {"field": "@timestamp"}},
            "fontes": {
                "terms": {"field": f"{CAMPO_DA_FONTE}.keyword", "size": 200},
                "aggs": presenca,
            },
        },
    }


def mapa_da_resposta(indice: str, campos: List[str], resposta: Dict[str, Any]) -> MapaDaEvidencia:
    agregacoes = resposta["aggregations"]
    periodo = agregacoes["periodo"]
    baldes = agregacoes["fontes"]["buckets"]
    return MapaDaEvidencia(
        indice=indice,
        eventos=resposta["hits"]["total"]["value"],
        primeiro_evento=periodo.get("min_as_string"),
        ultimo_evento=periodo.get("max_as_string"),
        fontes=fontes_do_mapa(campos, baldes),
    )


def fontes_do_mapa(campos: List[str], baldes: List[Dict[str, Any]]) -> List[FonteDeEvidencia]:
    nomeadas = [balde for balde in baldes if NOME_DE_FONTE.match(balde["key"])]
    demais = [balde for balde in baldes if not NOME_DE_FONTE.match(balde["key"])]
    fontes = [fonte_nomeada(campos, balde) for balde in nomeadas]
    if demais:
        fontes.append(demais_registros(campos, demais, [balde["key"] for balde in nomeadas]))
    return fontes


def fonte_nomeada(campos: List[str], balde: Dict[str, Any]) -> FonteDeEvidencia:
    presentes = campos_presentes(campos, [balde])
    return FonteDeEvidencia(
        nome=balde["key"],
        formato=formato_dos_campos(presentes),
        eventos=balde["doc_count"],
        campos=presentes,
        kql=kql_das_fontes([balde["key"]]),
    )


def demais_registros(campos: List[str], baldes: List[Dict[str, Any]], nomeadas: List[str]) -> FonteDeEvidencia:
    return FonteDeEvidencia(
        nome=gettext("other records"),
        formato=gettext("several formats"),
        agrupada=True,
        eventos=sum(balde["doc_count"] for balde in baldes),
        campos=campos_presentes(campos, baldes),
        kql=f"NOT {kql_das_fontes(nomeadas)}" if nomeadas else "",
    )


def campos_presentes(campos: List[str], baldes: List[Dict[str, Any]]) -> List[str]:
    presentes = [
        campo
        for posicao, campo in enumerate(campos)
        if any(balde[f"campo_{posicao}"]["doc_count"] > 0 for balde in baldes)
    ]
    return sorted(presentes, key=str.lower)


def estado_do_discover(kql: str) -> str:
    """Fragmento que o Discover lê: período largo e a busca em KQL.

    O período vai de cinco anos atrás a um ano à frente porque as ondas do
    cenário podem trazer eventos datados depois do dia do ensaio.
    """
    return (
        "#/?_g=(time:(from:now-5y,to:now%2B1y))"
        f"&_a=(query:(language:kuery,query:'{quote(rison_texto(kql), safe='')}'))"
    )


def rison_texto(texto: str) -> str:
    return texto.replace("!", "!!").replace("'", "!'")


def kql_das_fontes(nomes: List[str]) -> str:
    alternativas = " OR ".join(f'"{nome}"' for nome in nomes)
    return f"{CAMPO_DA_FONTE}:({alternativas})"
