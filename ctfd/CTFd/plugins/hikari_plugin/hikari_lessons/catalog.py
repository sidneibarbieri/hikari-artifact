# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Every commented solution of the installation, for whoever runs the event.

The competitor reaches one solution at a time, from inside the challenge, and
only when the execution allows. The organizer needs all of them at once: to
check a challenge before the event, to answer a question during it, and to
lead the debriefing after it. This is that view, and it is for admins only.
"""

from collections import defaultdict
from typing import Dict, List, Optional

from pydantic import BaseModel

from CTFd.models import Challenges, Flags, Solves, Tags, Users, db

from ..niveis import NIVEIS, nome_do_nivel

from .dto import LessonContent
from .models import ChallengeLesson
from .service import content_of



class SolutionEntry(BaseModel):
    challenge_id: int
    name: str
    category: str
    level: Optional[str]
    points: int
    accepted_answers: List[str]
    lesson: Optional[LessonContent]
    # Contas de competidor que acertaram; quem administra ou foi ocultado não conta.
    solved_by: int


class SolutionCategory(BaseModel):
    name: str
    entries: List[SolutionEntry]


class SolutionCatalog(BaseModel):
    categories: List[SolutionCategory]
    total: int
    without_lesson: List[str]
    never_solved: int


def _answers_by_challenge() -> Dict[int, List[str]]:
    respostas: Dict[int, List[str]] = defaultdict(list)
    for flag in Flags.query.order_by(Flags.id).all():
        respostas[flag.challenge_id].append(flag.content)
    return respostas


def _level_by_challenge() -> Dict[int, str]:
    return {tag.challenge_id: tag.value
            for tag in Tags.query.filter(Tags.value.in_(NIVEIS)).all()}


def _solves_by_challenge() -> Dict[int, int]:
    linhas = (db.session.query(Solves.challenge_id, db.func.count(db.distinct(Solves.account_id)))
              .join(Users, Users.id == Solves.user_id)
              .filter(Users.type == "user", Users.hidden.is_(False), Users.banned.is_(False))
              .group_by(Solves.challenge_id)
              .all())
    return dict(linhas)


def build_catalog() -> SolutionCatalog:
    """Group the visible challenges by category, in the order of their points."""
    desafios = (Challenges.query.filter(Challenges.state == "visible")
                .order_by(Challenges.category, Challenges.value, Challenges.name).all())
    licoes = {licao.challenge_id: licao for licao in ChallengeLesson.query.all()}
    respostas = _answers_by_challenge()
    niveis = _level_by_challenge()
    acertos = _solves_by_challenge()

    por_categoria: Dict[str, List[SolutionEntry]] = defaultdict(list)
    for desafio in desafios:
        licao = licoes.get(desafio.id)
        por_categoria[desafio.category].append(SolutionEntry(
            challenge_id=desafio.id,
            name=desafio.name,
            category=desafio.category,
            level=nome_do_nivel(niveis[desafio.id]) if desafio.id in niveis else None,
            points=desafio.value,
            accepted_answers=respostas.get(desafio.id, []),
            lesson=content_of(licao) if licao else None,
            solved_by=acertos.get(desafio.id, 0),
        ))

    entradas = [entrada for lista in por_categoria.values() for entrada in lista]
    return SolutionCatalog(
        categories=[SolutionCategory(name=nome, entries=lista)
                    for nome, lista in por_categoria.items()],
        total=len(entradas),
        without_lesson=[entrada.name for entrada in entradas if entrada.lesson is None],
        never_solved=sum(1 for entrada in entradas if entrada.solved_by == 0),
    )
