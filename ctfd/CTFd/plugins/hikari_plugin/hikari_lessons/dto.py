# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""What the study mode hands to a template or to a caller."""

from typing import Optional

from pydantic import BaseModel


class LessonContent(BaseModel):
    """The three parts of a lesson, as the author wrote them."""

    answer: str
    how_to_solve: str
    worth_knowing: Optional[str] = None


class LessonState(BaseModel):
    """What a given account may do with a challenge's solution right now."""

    challenge_id: int
    exists: bool
    # A execução em vigor permite abrir agora. Quem já abriu relê sempre: a
    # troca já foi feita, e fechar a porta depois seria cobrar duas vezes.
    available: bool
    opened: bool
    already_solved: bool
    content: Optional[LessonContent] = None

    @property
    def costs_the_score(self) -> bool:
        """Opening it now would give up the right to score this challenge."""
        return self.exists and not self.opened and not self.already_solved
