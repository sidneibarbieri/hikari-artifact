# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""As grafias equivalentes de um mesmo instante.

No RESEG 2026, dois desafios pediam o carimbo de um evento e aceitavam apenas
as formas ISO. O Kibana mostra o instante como `Jan 4, 2025 @ 19:29:35.041`, e
foi essa a grafia que os competidores digitaram — copiando corretamente a
evidência que a própria plataforma exibia — para receber "incorreto".

Aceitar a grafia que a ferramenta mostra não afrouxa a prova: o instante é o
mesmo, e quem o encontrou fez o trabalho. Ler errado o relógio continua errado.
"""

import re
from datetime import datetime, timezone
from typing import List
from zoneinfo import ZoneInfo

CARIMBO_ISO = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")

# O Kibana exibe no fuso do navegador, e a competição corre no de Brasília.
FUSO_EXIBIDO = ZoneInfo("America/Sao_Paulo")

# O mês vem do próprio Kibana, em inglês, e não da localidade da máquina que
# monta o pacote — que varia entre a estação e o contêiner.
MESES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
         "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def e_carimbo(valor: str) -> bool:
    return bool(CARIMBO_ISO.match(valor.strip()))


def _no_fuso_exibido(valor: str) -> datetime:
    instante = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
    if instante.tzinfo is None:
        instante = instante.replace(tzinfo=timezone.utc)
    return instante.astimezone(FUSO_EXIBIDO)


def como_o_siem_mostra(valor: str) -> str:
    """A grafia que o Kibana imprime na tabela de eventos."""
    momento = _no_fuso_exibido(valor)
    milissegundos = momento.microsecond // 1000
    return (f"{MESES[momento.month - 1]} {momento.day}, {momento.year} @ "
            f"{momento:%H:%M:%S}.{milissegundos:03d}")


def formas_equivalentes(valor: str) -> List[str]:
    """Todas as grafias aceitáveis do instante, sem repetir a que já veio."""
    if not e_carimbo(valor):
        return []
    momento = _no_fuso_exibido(valor)
    equivalentes = [como_o_siem_mostra(valor),
                    momento.isoformat(timespec="milliseconds"),
                    momento.astimezone(timezone.utc)
                    .isoformat(timespec="milliseconds").replace("+00:00", "Z")]
    return [forma for forma in dict.fromkeys(equivalentes) if forma != valor.strip()]
