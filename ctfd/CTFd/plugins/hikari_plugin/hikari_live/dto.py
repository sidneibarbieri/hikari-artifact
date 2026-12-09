# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
from typing import List, Optional

from pydantic import BaseModel


class LiveStanding(BaseModel):
    position: int
    account_id: int
    name: str
    score: int
    solves: int
    # Quando a conta chegou à pontuação que tem agora: o último acerto ou a
    # última dica aberta. É o desempate do placar oficial.
    score_reached_at: Optional[str]

    @property
    def em_disputa(self) -> bool:
        """Entra no placar quem acertou: saldo de pontos iniciais é verba para
        dicas, não mérito, e no treino toda equipe nasce com ele."""
        return self.solves > 0


class RecentSolve(BaseModel):
    occurred_at: str
    challenge_name: str
    user_name: str
    team_name: Optional[str]
    value: int
    first_blood: bool = False


class CompetitorCount(BaseModel):
    """Uma contagem por conta, pessoa ou equipe: primeiros acertos, fases abertas."""

    account_id: int
    name: str
    team_name: Optional[str]
    count: int


class TeamPrecision(BaseModel):
    """Desafios que a equipe resolveu, e quantos deles na primeira resposta."""

    name: str
    solved: int
    first_try: int


class TimelinePoint(BaseModel):
    occurred_at: str
    team_name: str
    score: int


class LevelCount(BaseModel):
    """Desafios de um nível de dificuldade: quantos foram resolvidos, de quantos existem."""

    level: str
    name: str
    solved: int
    total: int


class LeaderSummary(BaseModel):
    """A equipe em primeiro lugar na classificação, e o que a separa da segunda."""

    name: str
    score: int
    solved_challenges: int
    advantage: Optional[int] = None
    second_name: Optional[str] = None
    levels: List[LevelCount]
    # O acerto mais recente do líder diz à plateia se ele ainda avança.
    last_solve: Optional[str] = None
    last_solve_at: Optional[str] = None


class WaveMoment(BaseModel):
    """Uma fase da investigação que entrou no SIEM."""

    phase: int
    team_name: Optional[str]
    event_count: int
    released_at: str


class WaveProgress(BaseModel):
    total: int
    released: List[WaveMoment]


class LearningPulse(BaseModel):
    """Quanto se investiga agora: números que continuam dizendo algo com mil pessoas."""

    investigating_now: int
    siem_queries_last_hour: int


class Neighbor(BaseModel):
    name: str
    position: int
    gap: int


class TeamPosition(BaseModel):
    """Onde está a equipe de quem assiste, e com quem ela disputa."""

    name: str
    position: int
    total: int
    score: int
    gap_to_leader: Optional[int]
    above: Optional[Neighbor]
    below: Optional[Neighbor]


class LiveBoard(BaseModel):
    generated_at: str
    # The audience only needs the clock when it starts to matter. The board
    # reports what remains and lets the page decide when to show it.
    seconds_remaining: Optional[int] = None
    total_solves: int
    solved_challenges: int
    published_challenges: int
    # A competição como um todo: desafios resolvidos por ao menos uma equipe, por nível.
    levels: List[LevelCount]
    # Quem lidera a classificação; ausente enquanto ninguém pontuou.
    leader: Optional[LeaderSummary] = None
    active_teams: int
    active_users: int
    team_standings: List[LiveStanding]
    individual_standings: List[LiveStanding]
    recent_solves: List[RecentSolve]
    waves: WaveProgress
    pulse: LearningPulse
    timeline: List[TimelinePoint]


class FullRanking(BaseModel):
    """A classificação inteira, para quem quer achar a própria equipe longe do topo."""

    teams: List[LiveStanding]
    competitors: List[LiveStanding]
    my_team_id: Optional[int]
    my_user_id: Optional[int]
