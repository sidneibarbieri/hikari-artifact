# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Competition execution control for one isolated Hikari deployment."""

from datetime import datetime

from flask import Blueprint


def register(blueprint: Blueprint) -> None:
    """Attach administrative execution controls after plugin initialization."""
    from . import views
    from .timezone import format_local_time

    # Toda data e hora nas telas sai no fuso da instalação e no formato do idioma.
    blueprint.add_app_template_filter(format_local_time, "hora_local")
    blueprint.add_url_rule(
        "/admin/hikari/competitions",
        endpoint="hikari_competitions_dashboard",
        view_func=views.dashboard,
        methods=["GET", "POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/schedule",
        endpoint="hikari_competitions_schedule",
        view_func=views.schedule,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/start",
        endpoint="hikari_competitions_start",
        view_func=views.start,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/adjust",
        endpoint="hikari_competitions_adjust",
        view_func=views.adjust,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/reschedule",
        endpoint="hikari_competitions_reschedule",
        view_func=views.reschedule,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/pause",
        endpoint="hikari_competitions_pause",
        view_func=views.pause,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/resume",
        endpoint="hikari_competitions_resume",
        view_func=views.resume,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/finish",
        endpoint="hikari_competitions_finish",
        view_func=views.finish,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/team-size",
        endpoint="hikari_competitions_team_size",
        view_func=views.team_size,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/credits",
        endpoint="hikari_competitions_credits",
        view_func=views.credits,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/lesson-policy",
        endpoint="hikari_competitions_lesson_policy",
        view_func=views.lesson_policy,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/duration",
        endpoint="hikari_competitions_duration",
        view_func=views.duration,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/revert",
        endpoint="hikari_competitions_revert",
        view_func=views.revert,
        methods=["POST"],
    )
    blueprint.add_url_rule(
        "/admin/hikari/competitions/<int:run_id>/cancel",
        endpoint="hikari_competitions_cancel",
        view_func=views.cancel,
        methods=["POST"],
    )


def register_runtime_hooks(app: object) -> None:
    """Promote a scheduled execution when its configured start time arrives."""

    @app.before_request
    def synchronize_competition_execution() -> None:
        from .service import synchronize_active_run

        synchronize_active_run(datetime.utcnow())


def lessons_are_open() -> bool:
    """Whether the execution in force lets a competitor open a solution now."""
    from .lesson_policy import is_open
    from .window import run_on_display

    return is_open(run_on_display())


__all__ = ["lessons_are_open", "register", "register_runtime_hooks"]
