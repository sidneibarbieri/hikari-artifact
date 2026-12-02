# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
"""When a challenge's commented solution becomes available.

The solution costs the challenge, so releasing it while the execution is still
scoring gives a team a way to damage its own standing and nothing else. The
RESEG 2026 data is plain about it: of eleven teams that scored, only one stopped
early with time left. Nobody was blocked and idle.

What those teams did leave behind was between seventy-nine and a hundred and
twenty unsolved challenges each. That is the audience for the solution, and it
exists after the execution ends — which is why that is the default.
"""

from typing import Optional

from .models import CompetitionRun

NUNCA = "never"
DEPOIS_DO_FIM = "after_end"
DURANTE = "during"

POLITICAS = {
    NUNCA: "Nunca — a prova não oferece solução comentada",
    DEPOIS_DO_FIM: "Depois do encerramento — o competidor estuda o que não resolveu",
    DURANTE: "Durante a prova — treino, em que aprender vale mais que o placar",
}

PADRAO = DEPOIS_DO_FIM


def policy_of(run: Optional[CompetitionRun]) -> str:
    """The policy in force, falling back to the default for older executions."""
    if run is None:
        return PADRAO
    return run.lesson_policy or PADRAO


def challenges_stay_visible_after_end(run: Optional[CompetitionRun]) -> bool:
    """Whether competitors still reach the challenges once the execution ends.

    The solution lives inside the challenge, and CTFd closes the challenges at
    the end unless told otherwise. Offering the solution after the end without
    keeping the challenges open would promise a lesson nobody can reach. After
    the end CTFd checks an answer without recording it, so the score is safe.
    """
    return policy_of(run) != NUNCA


def is_open(run: Optional[CompetitionRun]) -> bool:
    """Whether a competitor may open a solution right now."""
    politica = policy_of(run)
    if politica == NUNCA:
        return False
    if politica == DURANTE:
        return True
    return run is not None and run.status == "finished"
