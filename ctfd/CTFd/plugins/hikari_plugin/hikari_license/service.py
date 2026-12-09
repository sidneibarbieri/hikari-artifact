# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Situação da licença desta instância, e o que ela impede.

A atestação existe para dois fins. Quem opera precisa saber sob que autorização
a instância roda, e quem detém os direitos precisa de registro de execução fora
de vigência. Nenhum dos dois exige derrubar a plataforma — derrubar uma prova em
andamento por causa de um relógio transformaria um controle comercial em risco
operacional, e o prejuízo cairia sobre o titular.

Por isso a única recusa possível é abrir uma competição NOVA, e só quando a
instalação declara `HIKARI_LICENSE_STRICT`. Uma prova já em andamento nunca é
interrompida.
"""

from datetime import date
from typing import Optional

from CTFd.plugins.hikari_plugin.settings import settings

from .dto import A_VENCER, SEM_LICENCA, VENCIDA, VIGENTE, LicenseStanding, LicenseTerm

# Um mês de aviso é o que permite renovar sem susto, e é o intervalo em que o
# titular espera ser procurado.
DIAS_DE_AVISO = 30


def declared_term() -> LicenseTerm:
    ajustes = settings()
    return LicenseTerm(holder=ajustes.license_holder,
                       licensed_to=ajustes.licensed_to,
                       valid_until=ajustes.license_valid_until or None)


def _parse_date(texto: Optional[str]) -> Optional[date]:
    return date.fromisoformat(texto) if texto else None


def _status_of(vencimento: Optional[date], hoje: date) -> str:
    if vencimento is None:
        return SEM_LICENCA
    if vencimento < hoje:
        return VENCIDA
    return A_VENCER if (vencimento - hoje).days <= DIAS_DE_AVISO else VIGENTE


def standing_on(hoje: date) -> LicenseStanding:
    """A situação da autorização na data informada."""
    termo = declared_term()
    vencimento = _parse_date(termo.valid_until)
    restantes = (vencimento - hoje).days if vencimento else None
    return LicenseStanding(holder=termo.holder, licensed_to=termo.licensed_to,
                           valid_until=termo.valid_until,
                           status=_status_of(vencimento, hoje),
                           days_remaining=restantes)


def current_standing() -> LicenseStanding:
    return standing_on(date.today())


def refuses_new_competition(standing: LicenseStanding) -> bool:
    """A licença impede abrir uma competição nova.

    Só recusa quando a instalação pediu imposição e a licença está vencida. Sem
    licença declarada nunca recusa: bloquear uma instalação recém-montada por
    falta de configuração castigaria o operador, não o uso indevido.
    """
    return settings().license_strict and standing.status == VENCIDA
