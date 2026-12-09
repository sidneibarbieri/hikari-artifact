# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""What the competition schedule looks like to whoever is watching.

Competitors asked, during the rehearsal, what time the competition would end.
The live board counted down and nothing else said anything, so the answer
existed only in the operator's head. This module turns the execution under way
into one description that every surface renders the same way.
"""

from datetime import datetime
from typing import Optional

from flask_babel import lazy_gettext
from pydantic import BaseModel

from .dto import split_credits
from .models import CompetitionRun
from .timezone import format_local_time, time_zone_name


ROTULOS_DE_ESTADO = {
    "scheduled": lazy_gettext("Not started yet"),
    "running": lazy_gettext("In progress"),
    "paused": lazy_gettext("Paused"),
    "finished": lazy_gettext("Finished"),
}


class CompetitionWindow(BaseModel):
    """The schedule of one execution, ready to be shown to a competitor."""

    name: str
    status: str
    status_label: str
    starts_at_label: Optional[str] = None
    ends_at_label: Optional[str] = None
    duration_minutes: int
    seconds_remaining: Optional[int] = None
    time_zone_label: str
    scoring_mode: str = "teams"
    organizers: list[str] = []
    supporters: list[str] = []


def current_window(now: Optional[datetime] = None) -> Optional[CompetitionWindow]:
    """Describe the execution that governs this deployment, if there is one."""
    run = run_on_display()
    if run is None:
        return None

    return CompetitionWindow(
        name=run.name,
        status=run.status,
        status_label=str(ROTULOS_DE_ESTADO.get(run.status, run.status)),
        starts_at_label=format_local_time(run.starts_at),
        ends_at_label=format_local_time(run.ends_at),
        duration_minutes=_duration_minutes(run),
        seconds_remaining=_seconds_remaining(run, now or datetime.utcnow()),
        time_zone_label=time_zone_name(),
        scoring_mode=run.scoring_mode,
        organizers=split_credits(run.organizers),
        supporters=split_credits(run.supporters),
    )


def _duration_minutes(run: CompetitionRun) -> int:
    """How long the execution lasts, measured on the window that is displayed.

    An execution ended early, or one whose deadline was adjusted, keeps the
    duration it was configured with. Showing that number next to a start and an
    end that disagree with it invites the reader to distrust all three, so the
    window itself is the source whenever it is complete.
    """
    if run.starts_at is None or run.ends_at is None:
        return run.duration_minutes
    return max(int((run.ends_at - run.starts_at).total_seconds() // 60), 0)


def run_on_display() -> Optional[CompetitionRun]:
    """Return the execution people are looking at.

    An active execution always wins. Once it ends, the board keeps showing it
    rather than falling silent, because the audience still wants to read when
    the competition ran.
    """
    active = (
        CompetitionRun.query.filter(CompetitionRun.status.in_(("scheduled", "running", "paused")))
        .order_by(CompetitionRun.id.desc())
        .first()
    )
    if active is not None:
        return active
    return (
        CompetitionRun.query.filter(CompetitionRun.status == "finished")
        .order_by(CompetitionRun.ends_at.desc())
        .first()
    )


def _seconds_remaining(run: CompetitionRun, now: datetime) -> Optional[int]:
    """Seconds left on the clock, counted only while the clock is running."""
    if run.status == "paused":
        return run.paused_remaining_seconds
    if run.status != "running" or run.ends_at is None:
        return None
    remaining = int((run.ends_at - now).total_seconds())
    return max(remaining, 0)
