# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Converte a telemetria exportada do QRadar em registros que a plataforma indexa.

Duas decisões governam esta conversão.

Os nomes de campo do QRadar são preservados como estão — `Command (custom)`,
`F5_Host (custom)`, `Low Level Category`. As dicas dos desafios citam esses
campos literalmente, e traduzi-los para o esquema ECS obrigaria a reescrever
cada dica, que é exatamente a classe de retrabalho onde defeitos nascem. O
índice aceita nomes com espaço e parêntese porque declara `subobjects: false`.

Os carimbos são reancorados, não sorteados. Cada conjunto guarda uma estrutura
temporal própria — rajadas, silêncios, ordem — e essa estrutura é o que torna a
investigação possível. A conversão preserva as proporções e apenas desloca o
intervalo para a janela da fase.
"""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

FUSO = "-03:00"
CAMPO_DE_ORIGEM = "Start Time"
FORMATO_DE_ORIGEM = "%b %d, %Y, %I:%M:%S %p"

# O QRadar exporta a hora com espaço estreito antes de AM/PM em alguns locales.
ESPACOS_ESTRANHOS = re.compile(r"[  ]")


def registros_de(caminho: Path) -> List[Dict]:
    """Os eventos do arquivo, seja ele uma lista ou um objeto que a embrulha."""
    with open(caminho, encoding="utf-8", errors="replace") as arquivo:
        conteudo = json.load(arquivo)
    if isinstance(conteudo, list):
        return conteudo
    lista = next((valor for valor in conteudo.values() if isinstance(valor, list)), None)
    if lista is None:
        raise ValueError(f"{caminho.name} não contém uma lista de eventos")
    return lista


def instante_de_origem(registro: Dict) -> Optional[datetime]:
    bruto = registro.get(CAMPO_DE_ORIGEM)
    if not bruto:
        return None
    return datetime.strptime(ESPACOS_ESTRANHOS.sub(" ", str(bruto)), FORMATO_DE_ORIGEM)


def _posicoes_relativas(registros: List[Dict]) -> List[float]:
    """Onde cada evento cai entre 0 e 1, conforme o tempo que ele já tinha.

    Conjunto sem carimbo de origem — dois dos oito não têm — recebe distribuição
    uniforme na ordem do arquivo, que é a ordem em que foi exportado.
    """
    instantes = [instante_de_origem(registro) for registro in registros]
    conhecidos = [instante for instante in instantes if instante is not None]
    if len(conhecidos) < 2:
        total = max(len(registros) - 1, 1)
        return [indice / total for indice in range(len(registros))]

    primeiro, ultimo = min(conhecidos), max(conhecidos)
    intervalo = (ultimo - primeiro).total_seconds()
    if intervalo <= 0:
        total = max(len(registros) - 1, 1)
        return [indice / total for indice in range(len(registros))]

    return [((instante - primeiro).total_seconds() / intervalo) if instante else 0.0
            for instante in instantes]


def ordenar_por_origem(registros: List[Dict]) -> List[Dict]:
    """Os eventos na ordem cronológica que a importação vai gravar.

    O QRadar exporta do mais recente para o mais antigo, então a ordem do
    arquivo não é a ordem em que o competidor vê os eventos. Conferir um
    gabarito de "primeiro" contra o arquivo cru apontaria para o evento oposto.

    Conjunto sem carimbo de origem mantém a ordem do arquivo, que é a mesma que
    `reancorar` usa para distribuí-lo na janela.
    """
    posicoes = _posicoes_relativas(registros)
    return [registro for _, registro in
            sorted(zip(posicoes, registros), key=lambda par: par[0])]


def _carimbo(momento: datetime) -> str:
    return momento.strftime("%Y-%m-%dT%H:%M:%S.") + f"{momento.microsecond // 1000:03d}{FUSO}"


def reancorar(registros: List[Dict], conjunto: str,
              comeco: datetime, fim: datetime) -> List[Dict]:
    """Devolve os eventos com `@timestamp` na janela pedida e o conjunto marcado.

    A ordem e as proporções do conjunto original são mantidas; só o intervalo
    absoluto muda.
    """
    if fim <= comeco:
        raise ValueError(f"Janela inválida para {conjunto}: {comeco} até {fim}")

    duracao = (fim - comeco).total_seconds()
    convertidos = []
    for registro, posicao in zip(registros, _posicoes_relativas(registros)):
        momento = comeco + timedelta(seconds=duracao * posicao)
        convertidos.append({**registro,
                            "@timestamp": _carimbo(momento),
                            "event.dataset": conjunto})
    # O QRadar exporta do mais recente para o mais antigo. O índice não se
    # importa com a ordem do arquivo, mas quem o abrir para conferir, sim.
    convertidos.sort(key=lambda evento: evento["@timestamp"])
    return convertidos
