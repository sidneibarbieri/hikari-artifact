# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""State transitions for one CTFd competition execution."""

from datetime import datetime, timedelta, timezone

from flask_babel import gettext, ngettext

from CTFd.models import Submissions, db
from CTFd.utils import get_config, set_config

from .lesson_policy import POLITICAS, challenges_stay_visible_after_end
from .models import CompetitionRun


ACTIVE_STATUSES = {"scheduled", "running", "paused"}


def active_run() -> CompetitionRun | None:
    """Return the only execution currently controlling this deployment."""
    return (
        CompetitionRun.query.filter(CompetitionRun.status.in_(ACTIVE_STATUSES))
        .order_by(CompetitionRun.id.desc())
        .first()
    )


# A draft has no start time yet, so the platform is closed with a window that
# has not begun. CTFd treats an empty schedule as "no restriction", which would
# leave challenges and the SIEM open during the registration window.
DRAFT_CLOSED_DAYS = 365


def close_for_draft(run: CompetitionRun, now: datetime) -> None:
    """Keep play closed while an execution is only a draft.

    Registration and team formation stay available; challenges, submissions
    and the SIEM open when the operator schedules or starts the run, which
    overwrites this placeholder window.
    """
    if active_run() is not None:
        return
    placeholder_start = now + timedelta(days=DRAFT_CLOSED_DAYS)
    set_config("ctf_name", run.name)
    set_config("start", int(placeholder_start.timestamp()))
    set_config("end", int((placeholder_start + timedelta(minutes=run.duration_minutes)).timestamp()))
    set_config("paused", False)
    set_config("hikari_competition_key", run.key)
    _apply_team_size(run)
    _apply_study_after_end(run)
    db.session.commit()


def schedule_run(run: CompetitionRun, starts_at: datetime, now: datetime) -> None:
    """Schedule a draft execution while keeping registration available."""
    other = active_run()
    if other is not None and other.id != run.id:
        raise ValueError(gettext("A run already controls this installation"))
    if run.status != "draft":
        raise ValueError(gettext("Only draft runs can be scheduled"))
    if starts_at <= now:
        raise ValueError(gettext("Choose a future time for the start"))
    _validate_scoring_mode(run)
    _refuse_without_license()

    run.starts_at = starts_at
    run.ends_at = starts_at + timedelta(minutes=run.duration_minutes)
    run.status = "scheduled"
    _apply_schedule(run, paused=False)
    db.session.commit()


def start_run(run: CompetitionRun, now: datetime) -> None:
    """Start a draft or scheduled execution immediately."""
    other = active_run()
    if other is not None and other.id != run.id:
        raise ValueError(gettext("There is already an active run on this installation"))
    if run.status not in {"draft", "scheduled"}:
        raise ValueError(gettext("The run cannot be started in its current state"))
    _validate_scoring_mode(run)
    _refuse_without_license()

    run.starts_at = now
    run.ends_at = now + timedelta(minutes=run.duration_minutes)
    run.status = "running"
    _apply_schedule(run, paused=False)
    _activate_initial_logs()
    db.session.commit()


def synchronize_active_run(now: datetime) -> CompetitionRun | None:
    """Apply scheduled start and end transitions when the application receives traffic."""
    run = active_run()
    if run is None:
        return None
    if run.status == "scheduled" and run.starts_at is not None and run.starts_at <= now:
        run.status = "running"
        # Every other transition writes CTFd's global window through
        # _apply_schedule. The automatic promotion has to write it too, or the
        # platform would open with whatever window the previous run left behind.
        _apply_schedule(run, paused=False)
        _activate_initial_logs()
        db.session.commit()
        return run
    if run.status == "running" and run.ends_at is not None and run.ends_at <= now:
        run.status = "finished"
        db.session.commit()
    return run


# A shortened run still has to leave people time to finish what they are
# doing, so the new deadline can never land on top of the present moment.
MINIMUM_REMAINING_MINUTES = 5


def adjust_run(run: CompetitionRun, minutes: int, now: datetime) -> None:
    """Move the deadline of a running execution forward or backward."""
    if run.status != "running" or run.ends_at is None:
        raise ValueError(gettext("Only a running run can have its time limit adjusted"))
    if run.ends_at <= now:
        raise ValueError(gettext("The run's time limit has already ended. Start a new run."))
    if minutes == 0 or abs(minutes) > 480 or minutes % 5:
        raise ValueError(gettext("Enter -480 to 480 minutes, in multiples of five"))

    adjusted = run.ends_at + timedelta(minutes=minutes)
    if adjusted < now + timedelta(minutes=MINIMUM_REMAINING_MINUTES):
        raise ValueError(
            gettext("The new time limit must leave at least %(minimo)s minutes. To end now, use Finish.",
                    minimo=MINIMUM_REMAINING_MINUTES)
        )

    run.ends_at = adjusted
    _apply_schedule(run, paused=False)
    db.session.commit()


def reschedule_start(run: CompetitionRun, minutes: int, now: datetime) -> None:
    """Move the start of a scheduled execution forward or backward.

    An opening ceremony that runs long, or a room that fills early, changes
    when play should begin and not how long it lasts. The duration travels
    with the start, so the operator answers one question instead of two.
    """
    if run.status != "scheduled" or run.starts_at is None:
        raise ValueError(gettext("Only a scheduled run can have its start moved"))
    if minutes == 0 or abs(minutes) > 480 or minutes % 5:
        raise ValueError(gettext("Enter -480 to 480 minutes, in multiples of five"))

    adjusted = run.starts_at + timedelta(minutes=minutes)
    if adjusted <= now:
        raise ValueError(gettext("The new start must be in the future. To begin now, use Start now."))

    run.starts_at = adjusted
    run.ends_at = adjusted + timedelta(minutes=run.duration_minutes)
    _apply_schedule(run, paused=False)
    db.session.commit()


def pause_run(run: CompetitionRun, now: datetime) -> None:
    """Pause a run and preserve its remaining active time."""
    if run.status != "running" or run.ends_at is None:
        raise ValueError(gettext("The run is not in progress"))
    remaining = int((run.ends_at - now).total_seconds())
    if remaining <= 0:
        raise ValueError(gettext("The run's time limit has already ended"))

    run.paused_remaining_seconds = remaining
    run.status = "paused"
    set_config("paused", True)
    db.session.commit()


def resume_run(run: CompetitionRun, now: datetime) -> None:
    """Resume a paused execution using the active time saved on pause."""
    if run.status != "paused":
        raise ValueError(gettext("The run is not paused"))
    if run.paused_remaining_seconds is None or run.paused_remaining_seconds <= 0:
        raise ValueError(gettext("The paused run has no valid remaining time"))

    run.ends_at = now + timedelta(seconds=run.paused_remaining_seconds)
    run.paused_remaining_seconds = None
    run.status = "running"
    _apply_schedule(run, paused=False)
    db.session.commit()


def finish_run(run: CompetitionRun, now: datetime) -> None:
    """End an execution and prevent further participant submissions."""
    if run.status not in ACTIVE_STATUSES:
        raise ValueError(gettext("The run has already finished"))

    run.ends_at = now
    run.paused_remaining_seconds = None
    run.status = "finished"
    _apply_schedule(run, paused=False)
    db.session.commit()


def change_team_size(run: CompetitionRun, limit: "int | None", now: datetime) -> None:
    """Define quantas pessoas cabem numa equipe, antes do início.

    Com a prova em andamento as equipes já estão formadas, e reduzir o limite
    não tiraria ninguém — só confundiria quem ainda tenta entrar.
    """
    if run.status not in {"draft", "scheduled"}:
        raise ValueError(gettext("The member limit can only be changed before the start"))
    run.team_size_limit = limit
    if run.status == "scheduled":
        _apply_team_size(run)
        db.session.commit()
        return
    db.session.commit()
    close_for_draft(run, now)


def change_lesson_policy(run: CompetitionRun, politica: str) -> None:
    """Decide quando a solução comentada abre, antes do início.

    Com a prova em andamento a regra já foi anunciada e entra nos dados da
    pesquisa: trocá-la no meio mudaria o comportamento de quem joga.
    """
    if run.status not in {"draft", "scheduled"}:
        raise ValueError(gettext("The solution policy can only be changed before the start"))
    if politica not in POLITICAS:
        raise ValueError(gettext("Unknown solution policy"))
    run.lesson_policy = politica
    db.session.commit()


def change_credits(run: CompetitionRun, organizers: "str | None",
                   supporters: "str | None") -> None:
    """Registra quem realiza e quem apoia a edição, em qualquer fase.

    Um apoio fechado na véspera ou durante a prova precisa aparecer no telão
    sem esperar a próxima edição.
    """
    run.organizers = organizers
    run.supporters = supporters
    db.session.commit()


def change_duration(run: CompetitionRun, total_minutes: int, now: datetime) -> None:
    """Set how long an execution will last, before anyone starts playing.

    A running execution moves its deadline with adjust_run, which preserves the
    time already played. Before the start there is nothing to preserve, so the
    duration is simply what the operator now says it is, and a scheduled run
    keeps its start while its end moves.
    """
    if run.status not in {"draft", "scheduled"}:
        raise ValueError(
            gettext("The duration can only be changed before the start. "
                    "With the run in progress, use Adjust deadline")
        )

    run.duration_minutes = total_minutes
    if run.status == "scheduled" and run.starts_at is not None:
        run.ends_at = run.starts_at + timedelta(minutes=total_minutes)
        _apply_schedule(run, paused=False)
        db.session.commit()
        return

    db.session.commit()
    close_for_draft(run, now)


def revert_to_draft(run: CompetitionRun, now: datetime) -> None:
    """Undo an execution opened by mistake, while nobody has scored yet.

    Every other transition moves forward, so an operator who starts the wrong
    execution minutes before the real one has no way back. Once a submission
    exists the execution is history and reverting would erase it, so from that
    point the way out is to finish it.

    Logs already released into the SIEM stay there. They belong to the same
    challenges and the SIEM is closed again while the execution is a draft, so
    the real start finds them in place instead of injecting duplicates.
    """
    if run.status not in ACTIVE_STATUSES:
        raise ValueError(
            gettext("Only a scheduled, running or paused run can return to draft")
        )

    scored = _submissions_since(run.starts_at)
    if scored:
        raise ValueError(
            ngettext("This run already recorded %(num)s submission. Use Finish to keep the result.",
                     "This run already recorded %(num)s submissions. Use Finish to keep the result.",
                     scored)
        )

    run.status = "draft"
    run.starts_at = None
    run.ends_at = None
    run.paused_remaining_seconds = None
    db.session.commit()
    # Only after the status is persisted does this stop being the active run,
    # which is what lets close_for_draft shut the play window again.
    close_for_draft(run, now)


def _submissions_since(moment: datetime | None) -> int:
    """Count submissions recorded from a moment onwards."""
    if moment is None:
        return 0
    return Submissions.query.filter(Submissions.date >= moment).count()


def cancel_run(run: CompetitionRun, now: datetime) -> None:
    """Cancel a scheduled execution while keeping play surfaces closed."""
    if run.status != "scheduled":
        raise ValueError(gettext("Only a scheduled run can be cancelled"))

    run.status = "cancelled"
    close_for_draft(run, now)


def _instante_em_utc(momento: datetime) -> int:
    """Converte o horário guardado da execução em segundos desde a época.

    As datas da execução são gravadas sem fuso e representam UTC. `timestamp()`
    sobre um datetime ingênuo interpreta o valor no fuso do processo: hoje o
    contêiner roda em UTC e o resultado está certo, mas uma imagem reconstruída
    com outro fuso deslocaria o início da competição em horas, sem nada acusar.
    Declarar o fuso remove essa dependência.
    """
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    return int(momento.timestamp())


def _apply_schedule(run: CompetitionRun, paused: bool) -> None:
    """Synchronize the active run with CTFd's global schedule settings."""
    if run.starts_at is None or run.ends_at is None:
        raise ValueError(gettext("The run needs a defined start and end"))
    set_config("ctf_name", run.name)
    set_config("user_mode", run.scoring_mode)
    set_config("start", _instante_em_utc(run.starts_at))
    set_config("end", _instante_em_utc(run.ends_at))
    set_config("paused", paused)
    set_config("hikari_competition_key", run.key)
    _apply_team_size(run)
    _apply_study_after_end(run)


def _apply_study_after_end(run: CompetitionRun) -> None:
    set_config("view_after_ctf", challenges_stay_visible_after_end(run))


def _apply_team_size(run: CompetitionRun) -> None:
    """Leva o limite da execução à regra que o CTFd já aplica em toda entrada.

    Convite, entrada direta, pedido e aprovação pelo capitão consultam a mesma
    configuração. Zero é como o CTFd diz sem limite.
    """
    set_config("team_size", run.team_size_limit or 0)


def _refuse_without_license() -> None:
    """Recusa abrir uma competição nova quando a licença está vencida.

    Só os dois pontos de abertura consultam esta guarda. A promoção automática
    de uma execução já agendada segue livre de propósito: interromper o que a
    operação já anunciou seria falha silenciosa, e derrubar prova em andamento
    transformaria controle comercial em risco operacional.
    """
    from CTFd.plugins.hikari_plugin.hikari_license import (
        current_standing,
        refuses_new_competition,
    )

    situacao = current_standing()
    if refuses_new_competition(situacao):
        raise ValueError(
            gettext("The license of this installation expired on %(data)s. Contact %(titular)s to "
                    "renew it before opening a new competition.",
                    data=situacao.valid_until, titular=situacao.holder))


def _validate_scoring_mode(run: CompetitionRun) -> None:
    """Prevent changing the score owner after participant data exists."""
    configured_mode = get_config("user_mode")
    if configured_mode == run.scoring_mode:
        return
    if Submissions.query.count() > 0:
        raise ValueError(
            gettext("The format cannot change on this installation because there are already "
                    "submissions. Use an isolated installation for the new run.")
        )


def _activate_initial_logs() -> None:
    """Release log sets belonging to visible challenges without prerequisites."""
    from CTFd.plugins.hikari_challenge import liberar_registros
    from CTFd.plugins.hikari_challenge.hikari_waves import liberar_ondas_iniciais

    liberar_ondas_iniciais(liberar_registros)
