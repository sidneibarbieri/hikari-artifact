# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Regras do termo: quando ele é exigido e quem já o aceitou.

Com HIKARI_RESEARCH_CONSENT=platform (o padrão), a plataforma pede o aceite a
cada competidor e o pacote de dados só leva quem aceitou a versão em vigor.
Com =external, a organização colheu o termo fora da plataforma (papel,
formulário próprio) e responde por ele; a plataforma não pergunta nem filtra.
"""

from typing import Set

from CTFd.models import db

from ..settings import settings
from .models import ConsentimentoDePesquisa

VERSAO_DO_TERMO = "1"
NA_PLATAFORMA = "platform"
FORA_DA_PLATAFORMA = "external"
MODOS = (NA_PLATAFORMA, FORA_DA_PLATAFORMA)


def modo() -> str:
    escolhido = settings().research_consent
    if escolhido not in MODOS:
        raise ValueError(f"HIKARI_RESEARCH_CONSENT must be one of {MODOS}, got {escolhido!r}.")
    return escolhido


def exigido() -> bool:
    return modo() == NA_PLATAFORMA


def aceitou(user_id: int) -> bool:
    return ConsentimentoDePesquisa.query.filter_by(
        user_id=user_id, versao_do_termo=VERSAO_DO_TERMO).first() is not None


def registrar(user_id: int) -> None:
    if aceitou(user_id):
        return
    db.session.add(ConsentimentoDePesquisa(user_id=user_id, versao_do_termo=VERSAO_DO_TERMO))
    db.session.commit()


def contas_que_aceitaram() -> Set[int]:
    linhas = ConsentimentoDePesquisa.query.filter_by(versao_do_termo=VERSAO_DO_TERMO)
    return {linha.user_id for linha in linhas}
