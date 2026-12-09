# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Commented solutions: read how a challenge is solved, in exchange for its points."""

from .models import ChallengeLesson, LessonUnlock
from .views import enforce_forfeit, register

__all__ = ["ChallengeLesson", "LessonUnlock", "enforce_forfeit", "register"]
