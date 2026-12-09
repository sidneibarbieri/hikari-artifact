# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
from flask import jsonify, render_template

from CTFd.utils.decorators import authed_only
from CTFd.utils.decorators.visibility import check_account_visibility, check_score_visibility
from CTFd.utils.user import authed, get_current_user

from CTFd.plugins.hikari_plugin.hikari_competitions.window import current_window

from .destaques import EntradasDosDestaques
from .dto import LiveBoard
from .podium import Podio, montar_podio
from .queries import (build_live_board, first_solves_by_user, full_ranking, phases_opened_by_team,
                      precision_by_team, team_name_by_user, team_position, visible_teams)


def podio_de(board: LiveBoard) -> Podio:
    """The podium the state of the competition supports: provisional while it runs, final at the end."""
    janela = current_window()
    return montar_podio(board, janela.status if janela else None, entradas_dos_destaques(board))


def entradas_dos_destaques(board: LiveBoard) -> EntradasDosDestaques:
    equipes = visible_teams()
    return EntradasDosDestaques(competidores=board.individual_standings,
                                equipe_de=team_name_by_user(),
                                primeiros_acertos=first_solves_by_user(),
                                precisao_das_equipes=precision_by_team(equipes),
                                fases_abertas=phases_opened_by_team(equipes))


@check_account_visibility
@check_score_visibility
def live_board():
    board = build_live_board()
    return render_template("hikari-live.html", board=board, podio=podio_de(board))


@check_account_visibility
@check_score_visibility
def live_data():
    board = build_live_board()
    return jsonify({**board.dict(), "podio": podio_de(board).dict()})


@check_account_visibility
@check_score_visibility
def podium():
    """The closing ceremony: revealed only when the competition ends."""
    board = build_live_board()
    return render_template("hikari-podio.html", board=board, podio=podio_de(board))


@authed_only
@check_score_visibility
def my_team_position():
    """A posição da equipe de quem assiste; nada para quem ainda não tem equipe."""
    user = get_current_user()
    posicao = team_position(user.team_id) if user.team_id else None
    return jsonify(posicao.dict() if posicao else None)


def _ranking_de_quem_assiste():
    user = get_current_user() if authed() else None
    return full_ranking(user.team_id if user else None, user.id if user else None)


@check_account_visibility
@check_score_visibility
def ranking():
    return render_template("hikari-classificacao.html", ranking=_ranking_de_quem_assiste())


@check_account_visibility
@check_score_visibility
def ranking_data():
    return jsonify(_ranking_de_quem_assiste().dict())
