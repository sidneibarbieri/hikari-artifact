# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
from flask import Blueprint

from . import views
from .numeros import milhar


def register(blueprint: Blueprint) -> None:
    # Pontos em todo placar com o mesmo separador: "4.700", e não "4700".
    blueprint.add_app_template_filter(milhar, "milhar")
    blueprint.add_url_rule(
        "/hikari/live",
        endpoint="hikari_live",
        view_func=views.live_board,
        methods=["GET"],
    )
    blueprint.add_url_rule(
        "/hikari/live/data",
        endpoint="hikari_live_data",
        view_func=views.live_data,
        methods=["GET"],
    )
    blueprint.add_url_rule(
        "/hikari/live/minha-posicao",
        endpoint="hikari_live_my_position",
        view_func=views.my_team_position,
        methods=["GET"],
    )
    # A classificação inteira: o telão mostra as dez primeiras, e quem está em
    # quingentésimo também quer ver com quem disputa.
    blueprint.add_url_rule(
        "/hikari/live/classificacao",
        endpoint="hikari_live_ranking",
        view_func=views.ranking,
        methods=["GET"],
    )
    blueprint.add_url_rule(
        "/hikari/live/classificacao/data",
        endpoint="hikari_live_ranking_data",
        view_func=views.ranking_data,
        methods=["GET"],
    )
    # A tela da premiação. Vive à parte do placar porque o momento é outro: não
    # se acompanha uma disputa, se anuncia um resultado — e ela precisa caber
    # numa fotografia de projetor.
    blueprint.add_url_rule(
        "/hikari/live/podio",
        endpoint="hikari_live_podium",
        view_func=views.podium,
        methods=["GET"],
    )


__all__ = ["register"]
