# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Persistence for the study mode of a challenge.

A challenge carries an optional lesson: the answer explained, the path that
reaches it, and one detail worth keeping. Reading the lesson costs the account
the right to score that challenge, and the trade is recorded here.
"""

from datetime import datetime

from CTFd.models import db


class ChallengeLesson(db.Model):
    """What the competitor reads after giving up the points."""

    __tablename__ = "hikari_challenge_lessons"

    challenge_id = db.Column(
        db.Integer,
        db.ForeignKey("challenges.id", ondelete="CASCADE"),
        primary_key=True,
    )
    answer = db.Column(db.Text, nullable=False)
    how_to_solve = db.Column(db.Text, nullable=False)
    worth_knowing = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    challenge = db.relationship("Challenges", foreign_keys=[challenge_id])


class LessonUnlock(db.Model):
    """The moment an account traded the points of a challenge for its lesson.

    Keyed by account, not by person: in team mode CTFd credits the team, so one
    member opening the lesson spends the whole team's claim on that challenge.
    """

    __tablename__ = "hikari_lesson_unlocks"
    __table_args__ = (
        db.UniqueConstraint("challenge_id", "account_id", name="uq_hikari_lesson_unlock"),
    )

    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(
        db.Integer,
        db.ForeignKey("challenges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    account_id = db.Column(db.Integer, nullable=False, index=True)
    opened_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    # True when the account had already solved the challenge: the lesson is
    # then pure review and no score was given up.
    already_solved = db.Column(db.Boolean, nullable=False, default=False)
    opened_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    challenge = db.relationship("Challenges", foreign_keys=[challenge_id])
    opened_by = db.relationship("Users", foreign_keys=[opened_by_user_id])
