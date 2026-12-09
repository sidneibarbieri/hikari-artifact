# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Admin-only views for configuring and controlling an execution."""

from datetime import datetime

from flask import flash, redirect, render_template, request, session, url_for
from flask_babel import gettext
from pydantic import ValidationError

from CTFd.models import db
from CTFd.utils.decorators import admins_only

from ..hikari_auth.views import google_mal_configurado, retorno_do_google
from .dto import CompetitionDraft, CreditsInput, DurationInput, TeamSizeInput
from .formatting import describe_duration
from .models import CompetitionRun
from .sequence import build_sequence
from . import service
from .timezone import parse_local_schedule, time_zone_name


def _now() -> datetime:
    return datetime.utcnow()


def _run_or_404(run_id: int) -> CompetitionRun:
    return CompetitionRun.query.filter_by(id=run_id).first_or_404()


@admins_only
def dashboard():
    if request.method == "POST":
        return _create_run()
    runs = CompetitionRun.query.order_by(CompetitionRun.id.desc()).all()
    return render_template(
        "hikari-competitions.html",
        runs=runs,
        active_run=service.active_run(),
        csrf_nonce=session.get("nonce"),
        describe_duration=describe_duration,
        sequence=build_sequence(),
        operator_time_zone=time_zone_name(),
        google_invalido=google_mal_configurado(),
        retorno_google=retorno_do_google(),
    )


def _create_run():
    try:
        draft = CompetitionDraft(
            key=request.form.get("key", ""),
            name=request.form.get("name", ""),
            scoring_mode=request.form.get("scoring_mode", ""),
            duration_hours=request.form.get("duration_hours", ""),
            duration_minutes=request.form.get("duration_minutes", ""),
            team_size_limit=request.form.get("team_size_limit", ""),
        )
    except ValidationError as error:
        flash(error.errors()[0]["msg"], "danger")
        return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))

    if CompetitionRun.query.filter_by(key=draft.key).first() is not None:
        flash(gettext("A run with this key already exists."), "danger")
        return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))

    run = CompetitionRun(
        key=draft.key,
        name=draft.name,
        scoring_mode=draft.scoring_mode,
        duration_minutes=draft.total_minutes,
        team_size_limit=draft.team_size_limit,
    )
    db.session.add(run)
    db.session.commit()
    # Close play until the operator schedules or starts this execution.
    service.close_for_draft(run, _now())
    flash(gettext("Run created. Review the scoring mode before starting it."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def start(run_id: int):
    run = _run_or_404(run_id)
    try:
        service.start_run(run, _now())
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(gettext("Run started and time limit applied to CTFd."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def schedule(run_id: int):
    run = _run_or_404(run_id)
    raw_start = request.form.get("starts_at", "")
    try:
        starts_at = parse_local_schedule(raw_start)
        service.schedule_run(run, starts_at, _now())
    except ValueError as error:
        flash(str(error) or gettext("Invalid start time"), "danger")
    else:
        flash(gettext("Run scheduled. Registration stays open until the start."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def adjust(run_id: int):
    run = _run_or_404(run_id)
    try:
        service.adjust_run(run, int(request.form.get("adjust_minutes", "0")), _now())
    except (TypeError, ValueError) as error:
        flash(str(error) or gettext("Invalid time limit adjustment"), "danger")
    else:
        flash(gettext("Time limit adjusted."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def reschedule(run_id: int):
    run = _run_or_404(run_id)
    try:
        service.reschedule_start(run, int(request.form.get("reschedule_minutes", "0")), _now())
    except (TypeError, ValueError) as error:
        flash(str(error) or gettext("Invalid new start time"), "danger")
    else:
        flash(gettext("Start moved. The end moved with it, keeping the duration."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def pause(run_id: int):
    run = _run_or_404(run_id)
    try:
        service.pause_run(run, _now())
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(gettext("Run paused. Submissions stay blocked until it resumes."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def resume(run_id: int):
    run = _run_or_404(run_id)
    try:
        service.resume_run(run, _now())
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(gettext("Run resumed with the remaining time preserved."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def finish(run_id: int):
    run = _run_or_404(run_id)
    try:
        service.finish_run(run, _now())
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(gettext("Run finished. Take the checkpoint before reusing the installation."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def team_size(run_id: int):
    run = _run_or_404(run_id)
    try:
        pedido = TeamSizeInput(team_size_limit=request.form.get("team_size_limit", ""))
        service.change_team_size(run, pedido.team_size_limit, _now())
    except ValidationError as error:
        flash(error.errors()[0]["msg"], "danger")
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(gettext("Member limit updated."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def credits(run_id: int):
    run = _run_or_404(run_id)
    try:
        pedido = CreditsInput(organizers=request.form.get("organizers", ""),
                              supporters=request.form.get("supporters", ""))
    except ValidationError as error:
        flash(error.errors()[0]["msg"], "danger")
    else:
        service.change_credits(run, CreditsInput.stored(pedido.organizers),
                               CreditsInput.stored(pedido.supporters))
        flash(gettext("Organizers and supporters updated."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def lesson_policy(run_id: int):
    run = _run_or_404(run_id)
    try:
        service.change_lesson_policy(run, request.form.get("lesson_policy", ""))
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(gettext("Solution policy updated."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def duration(run_id: int):
    run = _run_or_404(run_id)
    try:
        pedido = DurationInput(
            duration_hours=request.form.get("duration_hours", ""),
            duration_minutes=request.form.get("duration_minutes", ""),
        )
        service.change_duration(run, pedido.total_minutes, _now())
    except ValidationError as error:
        flash(error.errors()[0]["msg"], "danger")
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(gettext("Duration updated."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def revert(run_id: int):
    run = _run_or_404(run_id)
    try:
        service.revert_to_draft(run, _now())
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(gettext("Run returned to draft. The game is closed again."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))


@admins_only
def cancel(run_id: int):
    run = _run_or_404(run_id)
    try:
        service.cancel_run(run, _now())
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(gettext("Schedule cancelled."), "success")
    return redirect(url_for("hikariplugin.hikari_competitions_dashboard"))
