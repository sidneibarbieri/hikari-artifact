# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""The rules of the commented solution.

Opening one is a trade: the account reads how the answer is reached and gives up
the right to score that challenge. The trade is irreversible, and it is free
once the challenge is already solved — there is nothing left to give up.

Whether the trade is offered at all belongs to the execution, not here: see
``hikari_competitions.lesson_policy``.
"""

from datetime import datetime
from typing import Optional

from flask_babel import gettext

from CTFd.models import Solves, db
from CTFd.plugins.hikari_plugin.hikari_competitions import lessons_are_open

from .dto import LessonContent, LessonState
from .models import ChallengeLesson, LessonUnlock


def lesson_of(challenge_id: int) -> Optional[ChallengeLesson]:
    return ChallengeLesson.query.filter_by(challenge_id=challenge_id).first()


def unlock_of(challenge_id: int, account_id: int) -> Optional[LessonUnlock]:
    return LessonUnlock.query.filter_by(
        challenge_id=challenge_id, account_id=account_id).first()


def has_solved(challenge_id: int, account_id: int) -> bool:
    return db.session.query(
        Solves.query.filter_by(challenge_id=challenge_id, account_id=account_id).exists()
    ).scalar()


def score_is_forfeited(challenge_id: int, account_id: int) -> bool:
    """The account read the lesson before solving, so this challenge no longer scores."""
    unlock = unlock_of(challenge_id, account_id)
    return unlock is not None and not unlock.already_solved


def state_for(challenge_id: int, account_id: int) -> LessonState:
    lesson = lesson_of(challenge_id)
    if lesson is None:
        return LessonState(challenge_id=challenge_id, exists=False, available=False,
                           opened=False, already_solved=False)
    unlock = unlock_of(challenge_id, account_id)
    return LessonState(
        challenge_id=challenge_id,
        exists=True,
        available=unlock is not None or lessons_are_open(),
        opened=unlock is not None,
        already_solved=has_solved(challenge_id, account_id),
        content=content_of(lesson) if unlock is not None else None,
    )


def content_of(lesson: ChallengeLesson) -> LessonContent:
    return LessonContent(answer=lesson.answer, how_to_solve=lesson.how_to_solve,
                         worth_knowing=lesson.worth_knowing)


def open_lesson(challenge_id: int, account_id: int, user_id: int) -> LessonState:
    """Record the trade and hand back the lesson.

    Opening twice is not an error: the account already paid, and asking again
    is just re-reading.
    """
    lesson = lesson_of(challenge_id)
    if lesson is None:
        raise ValueError(gettext("This challenge has no commented solution"))

    unlock = unlock_of(challenge_id, account_id)
    if unlock is None and not lessons_are_open():
        raise PermissionError(
            gettext("The commented solution of this competition is not released yet"))
    if unlock is None:
        unlock = LessonUnlock(
            challenge_id=challenge_id,
            account_id=account_id,
            opened_by_user_id=user_id,
            already_solved=has_solved(challenge_id, account_id),
            opened_at=datetime.utcnow(),
        )
        db.session.add(unlock)
        db.session.commit()

    return LessonState(challenge_id=challenge_id, exists=True, available=True,
                       opened=True, already_solved=unlock.already_solved,
                       content=content_of(lesson))
