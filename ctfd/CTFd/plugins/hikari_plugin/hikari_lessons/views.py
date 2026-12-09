# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Routes and enforcement for the commented solution.

Two public entry points: ``register`` attaches the participant routes and the
organizer's catalog to the Hikari blueprint, and ``enforce_forfeit`` refuses a submission on a challenge
whose solution the account already read.
"""

from typing import Optional

from flask import Flask, abort, jsonify, render_template, request
from flask_babel import gettext

from CTFd.utils.decorators import admins_only, authed_only
from CTFd.utils.user import get_current_user

from . import service
from .catalog import build_catalog

# CTFd routes every flag submission through this endpoint. Refusing here keeps
# the study mode independent of the challenge type.
ENDPOINT_DA_SUBMISSAO = "api.challenges_challenge_attempt"

def register(blueprint: object) -> None:
    """Attach the study-mode routes to the Hikari blueprint."""
    blueprint.add_url_rule(
        "/hikari/challenges/<int:challenge_id>/licao",
        endpoint="hikari_lesson_state",
        view_func=read_state,
        methods=["GET"],
    )
    blueprint.add_url_rule(
        "/hikari/challenges/<int:challenge_id>/aprender",
        endpoint="hikari_lesson_open",
        view_func=open_lesson,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/solucoes",
        endpoint="hikari_lesson_catalog",
        view_func=catalog,
        methods=["GET"],
    )


@admins_only
def catalog():
    """All commented solutions, for checking before and leading the debriefing after."""
    return render_template("hikari-solucoes.html", catalogo=build_catalog())


@authed_only
def read_state(challenge_id: int):
    """What this account may do with the lesson, and its content once opened."""
    account_id = get_current_user().account_id
    return jsonify(service.state_for(challenge_id, account_id).dict())


@authed_only
def open_lesson(challenge_id: int):
    """Trade the score of this challenge for its solution."""
    user = get_current_user()
    state = service.state_for(challenge_id, user.account_id)
    if not state.exists:
        abort(404)
    if not state.available:
        return jsonify(state.dict()), 403
    return jsonify(service.open_lesson(challenge_id, user.account_id, user.id).dict())


def _challenge_id_submitted() -> Optional[int]:
    """O desafio da tentativa, ou nada quando o corpo não traz um identificador inteiro."""
    body = request.get_json(silent=True) or request.form
    bruto = str(body.get("challenge_id", "")).strip()
    return int(bruto) if bruto.isdigit() else None


def enforce_forfeit(app: Flask) -> None:
    """Refuse submissions on challenges whose lesson this account already read."""

    @app.before_request
    def _refuse_forfeited_challenge():
        if request.endpoint != ENDPOINT_DA_SUBMISSAO or request.method != "POST":
            return None
        user = get_current_user()
        if user is None:
            return None
        challenge_id = _challenge_id_submitted()
        # Uma tentativa sem desafio válido derrubava a rota com 500 antes de chegar ao CTFd.
        if challenge_id is None:
            erros = {"challenge_id": gettext("Invalid challenge.")}
            return jsonify({"success": False, "errors": erros}), 400
        if not service.score_is_forfeited(challenge_id, user.account_id):
            return None
        return jsonify({"success": True,
                        "data": {"status": "incorrect", "message": gettext(
            "This challenge became study material for your team: the commented solution was "
            "opened, so it no longer scores.")}}), 403
