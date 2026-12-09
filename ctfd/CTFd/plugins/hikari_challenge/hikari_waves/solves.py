# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Quais desafios já foram resolvidos, sob o critério da modalidade em vigor."""

from CTFd.models import Solves
from CTFd.utils import get_config


def modalidade_por_equipe() -> bool:
    return get_config("user_mode") == "teams"


def conta_que_pontua(user, team):
    """A equipe, em modalidade por equipe; a pessoa, na individual."""
    return team if modalidade_por_equipe() and team is not None else user


def move_a_prova(user, team) -> bool:
    """Se um acerto desta conta pode liberar evidência para todas as equipes.

    A onda é uma só para a competição inteira. Uma equipe oculta — a da
    organização, a de teste — que resolvesse um portão publicaria a fase
    seguinte para todos antes da hora, e uma banida seguiria empurrando uma
    prova da qual foi retirada.
    """
    conta = conta_que_pontua(user, team)
    return not (conta.hidden or conta.banned)


def desafios_resolvidos(user, team) -> set:
    """Os desafios que contam como resolvidos para quem acabou de submeter.

    Em modalidade por equipe o CTFd destrava um desafio quando QUALQUER membro
    cumpriu o pré-requisito. Contar só os acertos de quem submeteu faria a onda
    ficar presa sempre que a equipe dividisse o trabalho entre seus membros,
    que é justamente como equipes jogam.
    """
    if modalidade_por_equipe() and team is not None:
        consulta = Solves.query.filter_by(team_id=team.id)
    else:
        consulta = Solves.query.filter_by(user_id=user.id)
    return {solve.challenge_id for solve in consulta.all()}
