# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from flask_babel import ngettext
from sqlalchemy import func

from CTFd.models import Awards, Challenges, Solves, Submissions, Tags, Teams, Users, db
from CTFd.utils.scores import get_team_standings, get_user_standings

from CTFd.plugins.hikari_challenge.hikari_waves.models import WaveRelease
from CTFd.plugins.hikari_plugin.hikari_activity.models import HikariActivity
from CTFd.plugins.hikari_plugin.hikari_models import DesafioHikariModelo
from CTFd.plugins.hikari_plugin.niveis import NIVEIS, nome_do_nivel

from .dto import (CompetitorCount, FullRanking, LeaderSummary, LearningPulse, LevelCount, LiveBoard,
                  LiveStanding, Neighbor, RecentSolve, TeamPosition, TeamPrecision, TimelinePoint,
                  WaveMoment, WaveProgress)

# Abrir um desafio, responder ou buscar no SIEM é investigar. Entrar e sair, não.
INVESTIGACAO = ("challenge.view", "challenge.attempt", "kibana.open", "kibana.query")
QUEM_INVESTIGA_AGORA = timedelta(minutes=15)
UMA_HORA = timedelta(hours=1)


def seconds_remaining() -> Optional[int]:
    """Return the seconds left in the execution under way, if any.

    A paused execution has no running clock, and a board shown before the
    start or after the end has nothing to count down.
    """
    from CTFd.plugins.hikari_plugin.hikari_competitions.models import CompetitionRun

    run = (
        CompetitionRun.query.filter(CompetitionRun.status == "running")
        .order_by(CompetitionRun.id.desc())
        .first()
    )
    if run is None or run.ends_at is None:
        return None
    return max(0, int((run.ends_at - datetime.utcnow()).total_seconds()))


def build_live_board(limit: int = 10) -> LiveBoard:
    teams = visible_teams()
    users = visible_users()
    team_standings = standings_for_teams(teams, limit=limit)
    niveis = level_by_challenge()
    individual_standings = standings_for_users(users, limit=limit)

    return LiveBoard(
        generated_at=isoformat(datetime.utcnow()),
        seconds_remaining=seconds_remaining(),
        total_solves=total_solves(),
        solved_challenges=solved_challenges(),
        published_challenges=published_challenges(),
        levels=count_by_level(solved_challenge_ids(), niveis),
        leader=leader_summary(team_standings, niveis),
        active_teams=len(teams),
        active_users=len(users),
        team_standings=team_standings,
        individual_standings=individual_standings,
        recent_solves=recent_solves(limit=12),
        waves=wave_progress(),
        pulse=learning_pulse(datetime.utcnow()),
        timeline=team_timeline(team_standings[:5]),
    )


def visible_teams() -> List[Teams]:
    return (
        Teams.query.filter_by(hidden=False, banned=False)
        .order_by(Teams.name.asc())
        .all()
    )


def visible_users() -> List[Users]:
    return (
        Users.query.filter_by(hidden=False, banned=False, type="user")
        .order_by(Users.name.asc())
        .all()
    )


def standings_for_teams(teams: Sequence[Teams], limit: int) -> List[LiveStanding]:
    solve_scores = grouped_solve_scores(Solves.team_id)
    award_scores = grouped_award_scores(Awards.team_id)
    standings = [
        standing_from_account(team.id, team.name, solve_scores, award_scores)
        for team in teams
    ]
    return ranked_standings(standings, official_positions(get_team_standings(), "team_id"))[:limit]


def standings_for_users(users: Sequence[Users], limit: int) -> List[LiveStanding]:
    solve_scores = grouped_solve_scores(Solves.user_id)
    award_scores = grouped_award_scores(Awards.user_id)
    standings = [
        standing_from_account(user.id, user.name, solve_scores, award_scores)
        for user in users
    ]
    return ranked_standings(standings, official_positions(get_user_standings(), "user_id"))[:limit]


def official_positions(official_standings, id_column: str) -> Dict[int, int]:
    """A ordem do placar oficial do CTFd, conta por conta.

    O ao vivo, o pódio e a cerimônia não decidem desempate por conta própria:
    um critério diferente do placar oficial poderia coroar no telão uma equipe
    que o placar oficial põe em segundo. O CTFd ordena por pontos, depois por
    quem chegou antes à pontuação (último acerto ou última dica), depois pela
    ordem em que esse último registro foi gravado.
    """
    return {getattr(row, id_column): position for position, row in enumerate(official_standings)}


def grouped_solve_scores(group_column) -> Dict[int, Tuple[int, int, Optional[datetime]]]:
    rows = (
        db.session.query(
            group_column.label("account_id"),
            db.func.sum(Challenges.value).label("score"),
            db.func.count(Solves.id).label("solves"),
            db.func.max(Solves.date).label("last_solve_at"),
        )
        .join(Challenges, Solves.challenge_id == Challenges.id)
        .filter(group_column.isnot(None), Challenges.value != 0)
        .group_by(group_column)
        .all()
    )
    return {
        int(row.account_id): (int(row.score or 0), int(row.solves or 0), row.last_solve_at)
        for row in rows
    }


def grouped_award_scores(group_column) -> Dict[int, Tuple[int, Optional[datetime]]]:
    rows = (
        db.session.query(
            group_column.label("account_id"),
            db.func.sum(Awards.value).label("score"),
            db.func.max(Awards.date).label("last_award_at"),
        )
        .filter(group_column.isnot(None), Awards.value != 0)
        .group_by(group_column)
        .all()
    )
    return {int(row.account_id): (int(row.score or 0), row.last_award_at) for row in rows}


def standing_from_account(
    account_id: int,
    name: str,
    solve_scores: Dict[int, Tuple[int, int, Optional[datetime]]],
    award_scores: Dict[int, Tuple[int, Optional[datetime]]],
) -> LiveStanding:
    solve_score, solves, last_solve_at = solve_scores.get(account_id, (0, 0, None))
    award_score, last_award_at = award_scores.get(account_id, (0, None))
    momentos = [momento for momento in (last_solve_at, last_award_at) if momento is not None]
    return LiveStanding(
        position=0,
        account_id=account_id,
        name=name,
        score=solve_score + award_score,
        solves=solves,
        score_reached_at=isoformat(max(momentos)) if momentos else None,
    )


def ranked_standings(standings: Iterable[LiveStanding], official: Dict[int, int]) -> List[LiveStanding]:
    """Quem está no placar oficial vem na ordem dele; quem não pontuou, depois, por nome."""
    ranked = sorted(
        standings,
        key=lambda item: (official.get(item.account_id, len(official)), item.name.lower()),
    )
    return [
        item.copy(update={"position": position})
        for position, item in enumerate(ranked, start=1)
    ]


def first_blood_solve_ids() -> set:
    """Ids of the solves that landed first on their challenge.

    Being first is a property of the solves already recorded, so it is derived
    here instead of stored, which keeps a single source of truth. Hidden and
    banned accounts are excluded, matching the rest of the board.
    """
    rows = (
        db.session.query(db.func.min(Solves.id))
        .join(Users, Solves.user_id == Users.id)
        .filter(Users.hidden == False, Users.banned == False, Users.type == "user")
        .group_by(Solves.challenge_id)
        .all()
    )
    return {row[0] for row in rows}


def first_solves_by_user() -> List[CompetitorCount]:
    """How many challenges each competitor solved before anyone else."""
    primeiros = first_blood_solve_ids()
    if not primeiros:
        return []
    rows = (
        db.session.query(Users.id, Users.name, Teams.name.label("team_name"),
                         func.count(Solves.id).label("quantidade"))
        .join(Users, Solves.user_id == Users.id)
        .outerjoin(Teams, Users.team_id == Teams.id)
        .filter(Solves.id.in_(primeiros))
        .group_by(Users.id, Users.name, Teams.name)
        .all()
    )
    return [CompetitorCount(account_id=row.id, name=row.name, team_name=row.team_name,
                            count=int(row.quantidade))
            for row in rows]


def precision_by_team(teams: Sequence[Teams]) -> List[TeamPrecision]:
    """Desafios resolvidos por equipe visível, e quantos sem nenhuma resposta recusada antes.

    Depois do acerto o CTFd não aceita nova resposta, então toda recusa de um par
    equipe e desafio resolvido aconteceu antes do acerto.
    """
    resolvidos: Dict[int, Set[int]] = defaultdict(set)
    for team_id, challenge_id in (db.session.query(Solves.team_id, Solves.challenge_id)
                                  .filter(Solves.team_id.isnot(None)).all()):
        resolvidos[team_id].add(challenge_id)
    com_recusa = set(db.session.query(Submissions.team_id, Submissions.challenge_id)
                     .filter(Submissions.type == "incorrect", Submissions.team_id.isnot(None)).distinct().all())
    return [TeamPrecision(name=team.name, solved=len(resolvidos[team.id]),
                          first_try=sum(1 for desafio in resolvidos[team.id] if (team.id, desafio) not in com_recusa))
            for team in teams if resolvidos.get(team.id)]


def phases_opened_by_team(teams: Sequence[Teams]) -> List[CompetitorCount]:
    """Quantas fases da investigação cada equipe visível abriu para todas, com um acerto."""
    abertas = dict(db.session.query(WaveRelease.team_id, func.count(WaveRelease.id))
                   .filter(WaveRelease.team_id.isnot(None)).group_by(WaveRelease.team_id).all())
    return [CompetitorCount(account_id=team.id, name=team.name, count=int(abertas[team.id]))
            for team in teams if abertas.get(team.id)]


def team_name_by_user() -> Dict[int, str]:
    rows = (
        db.session.query(Users.id, Teams.name)
        .join(Teams, Users.team_id == Teams.id)
        .filter(Users.type == "user")
        .all()
    )
    return {int(user_id): team_name for user_id, team_name in rows}


def recent_solves(limit: int) -> List[RecentSolve]:
    first_bloods = first_blood_solve_ids()
    rows = (
        db.session.query(
            Solves.id,
            Solves.date,
            Challenges.name.label("challenge_name"),
            Challenges.value,
            Users.name.label("user_name"),
            Teams.name.label("team_name"),
        )
        .join(Challenges, Solves.challenge_id == Challenges.id)
        .join(Users, Solves.user_id == Users.id)
        .outerjoin(Teams, Solves.team_id == Teams.id)
        .filter(Users.hidden == False, Users.banned == False, Users.type == "user")
        .order_by(Solves.date.desc())
        .limit(limit)
        .all()
    )
    return [
        RecentSolve(
            occurred_at=isoformat(row.date),
            challenge_name=row.challenge_name,
            user_name=row.user_name,
            team_name=row.team_name,
            value=int(row.value or 0),
            first_blood=row.id in first_bloods,
        )
        for row in rows
    ]


def team_timeline(standings: Sequence[LiveStanding]) -> List[TimelinePoint]:
    team_ids = [standing.account_id for standing in standings if standing.em_disputa]
    if not team_ids:
        return []

    rows = (
        db.session.query(
            Solves.team_id,
            Teams.name.label("team_name"),
            Solves.date,
            Challenges.value,
        )
        .join(Teams, Solves.team_id == Teams.id)
        .join(Challenges, Solves.challenge_id == Challenges.id)
        .filter(Solves.team_id.in_(team_ids), Challenges.value != 0)
        .order_by(Solves.date.asc(), Solves.id.asc())
        .all()
    )

    scores = defaultdict(int)
    points = []
    for row in rows:
        scores[row.team_id] += int(row.value or 0)
        points.append(
            TimelinePoint(
                occurred_at=isoformat(row.date),
                team_name=row.team_name,
                score=scores[row.team_id],
            )
        )
    return points


def solved_challenges() -> int:
    """How many distinct challenges someone has already solved.

    The solve counter alone leaves an audience guessing how far the competition
    has travelled: it grows with every team that repeats the same answer. This
    counts each challenge once, so the board can say how much of the set has
    fallen.
    """
    return len(solved_challenge_ids())


def published_challenges() -> int:
    """Challenges a competitor can reach, which is what the ratio compares to."""
    return int(Challenges.query.filter_by(state="visible").count())


def level_by_challenge() -> Dict[int, str]:
    """O nível de cada desafio visível, pela etiqueta; sem etiqueta, a faixa de pontos."""
    visiveis = Challenges.query.filter_by(state="visible").with_entities(Challenges.id, Challenges.value).all()
    etiquetas = {tag.challenge_id: tag.value for tag in Tags.query.filter(Tags.value.in_(NIVEIS)).all()}
    return {int(identificador): etiquetas.get(identificador, ngettext("%(num)s point", "%(num)s points", valor))
            for identificador, valor in visiveis}


def _ordem_dos_niveis(nivel: str) -> tuple:
    return (NIVEIS.index(nivel), "") if nivel in NIVEIS else (len(NIVEIS), nivel)


def count_by_level(resolvidos: Set[int], niveis: Dict[int, str]) -> List[LevelCount]:
    totais = Counter(niveis.values())
    feitos = Counter(niveis[desafio] for desafio in resolvidos if desafio in niveis)
    return [LevelCount(level=nivel, name=nome_do_nivel(nivel), solved=feitos.get(nivel, 0), total=total)
            for nivel, total in sorted(totais.items(), key=lambda item: _ordem_dos_niveis(item[0]))]


def solved_challenge_ids(account_id: Optional[int] = None) -> Set[int]:
    """Desafios distintos resolvidos por competidores visíveis, ou por uma conta só."""
    consulta = (Solves.query.join(Users, Solves.user_id == Users.id)
                .filter(Users.hidden == False, Users.banned == False, Users.type == "user"))
    if account_id is not None:
        consulta = consulta.filter(Solves.account_id == account_id)
    return {int(linha[0]) for linha in consulta.with_entities(Solves.challenge_id).distinct().all()}


def last_solve_of(account_id: int) -> Optional[Tuple[str, datetime]]:
    """O desafio que a conta resolveu por último, contando só competidores visíveis."""
    return (Solves.query.join(Users, Solves.user_id == Users.id)
            .join(Challenges, Solves.challenge_id == Challenges.id)
            .filter(Solves.account_id == account_id, Users.hidden == False, Users.banned == False, Users.type == "user")
            .order_by(Solves.date.desc(), Solves.id.desc())
            .with_entities(Challenges.name, Solves.date)
            .first())


def leader_summary(standings: Sequence[LiveStanding], niveis: Dict[int, str]) -> Optional[LeaderSummary]:
    """O primeiro da classificação — o mesmo do pódio —, e não quem resolveu mais desafios."""
    pontuaram = [equipe for equipe in standings if equipe.em_disputa]
    if not pontuaram:
        return None
    lider = pontuaram[0]
    segundo = pontuaram[1] if len(pontuaram) > 1 else None
    resolvidos = solved_challenge_ids(lider.account_id)
    ultimo = last_solve_of(lider.account_id)
    return LeaderSummary(
        name=lider.name,
        score=lider.score,
        solved_challenges=len(resolvidos),
        advantage=lider.score - segundo.score if segundo else None,
        second_name=segundo.name if segundo else None,
        levels=count_by_level(resolvidos, niveis),
        last_solve=ultimo[0] if ultimo else None,
        last_solve_at=isoformat(ultimo[1]) if ultimo else None,
    )


def total_solves() -> int:
    """Count the solves this board is willing to show.

    Every other query here leaves out hidden and banned accounts, so counting
    all of them let an administrator testing a flag raise the number the
    audience reads on the projector.
    """
    return int(
        Solves.query.join(Users, Solves.user_id == Users.id)
        .filter(Users.hidden == False, Users.banned == False, Users.type == "user")
        .count()
    )


def isoformat(value: Optional[datetime]) -> Optional[str]:
    if value is None:
        return None
    return value.replace(microsecond=0).isoformat() + "Z"


def wave_progress() -> WaveProgress:
    """As fases da investigação que já entraram no SIEM, na ordem em que caíram."""
    total = DesafioHikariModelo.query.filter(DesafioHikariModelo.log_filename.isnot(None)).count()
    liberadas = WaveRelease.query.order_by(WaveRelease.released_at, WaveRelease.id).all()
    equipes = dict(db.session.query(Teams.id, Teams.name).filter(
        Teams.id.in_({onda.team_id for onda in liberadas if onda.team_id})).all())
    return WaveProgress(total=total, released=[
        WaveMoment(phase=fase, team_name=equipes.get(onda.team_id), event_count=onda.event_count,
                   released_at=isoformat(onda.released_at))
        for fase, onda in enumerate(liberadas, start=1)
    ])


def _atividade_de_competidores(desde: datetime):
    return (
        HikariActivity.query.join(Users, HikariActivity.actor_id == Users.id)
        .filter(HikariActivity.occurred_at >= desde, Users.type == "user",
                Users.hidden == False, Users.banned == False)
    )


def learning_pulse(agora: datetime) -> LearningPulse:
    investigando = (
        _atividade_de_competidores(agora - QUEM_INVESTIGA_AGORA)
        .filter(HikariActivity.event_type.in_(INVESTIGACAO))
        .with_entities(func.count(func.distinct(HikariActivity.actor_id)))
        .scalar()
    )
    buscas = (
        _atividade_de_competidores(agora - UMA_HORA)
        .filter(HikariActivity.event_type == "kibana.query")
        .count()
    )
    return LearningPulse(investigating_now=int(investigando or 0), siem_queries_last_hour=buscas)


def _vizinho(standing: Optional[LiveStanding], score: int) -> Optional[Neighbor]:
    if standing is None:
        return None
    return Neighbor(name=standing.name, position=standing.position, gap=abs(standing.score - score))


def team_position(team_id: int) -> Optional[TeamPosition]:
    """A equipe na classificação inteira, e não só entre as dez que o telão mostra."""
    classificacao = standings_for_teams(visible_teams(), limit=None)
    indice = next((i for i, linha in enumerate(classificacao) if linha.account_id == team_id), None)
    if indice is None:
        return None
    equipe = classificacao[indice]
    lider = classificacao[0]
    return TeamPosition(
        name=equipe.name, position=equipe.position, total=len(classificacao), score=equipe.score,
        gap_to_leader=lider.score - equipe.score if indice else None,
        above=_vizinho(classificacao[indice - 1] if indice else None, equipe.score),
        below=_vizinho(classificacao[indice + 1] if indice + 1 < len(classificacao) else None, equipe.score),
    )


def full_ranking(team_id: Optional[int], user_id: Optional[int]) -> FullRanking:
    return FullRanking(teams=standings_for_teams(visible_teams(), limit=None),
                       competitors=standings_for_users(visible_users(), limit=None),
                       my_team_id=team_id, my_user_id=user_id)
