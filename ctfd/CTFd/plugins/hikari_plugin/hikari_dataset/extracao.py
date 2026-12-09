# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Lê do banco os registros de uma edição e os entrega já no esquema do pacote.

Cada função cobre uma tabela. Só entram contas de competidores e o que aconteceu
dentro da janela da prova; identidade sai daqui como pseudônimo.
"""

import json
from datetime import datetime, timezone
from typing import Iterator, List

from CTFd.models import Challenges, Flags, Hints, Solves, Submissions, Tags, Unlocks, Users
from CTFd.utils.scores import get_standings

from ..hikari_activity.models import HikariActivity
from ..hikari_challenge_library.dto import DIFICULDADES
from ..hikari_challenge_library.models import ChallengeLibraryEntry
from ..hikari_competitions.models import CompetitionRun
from ..hikari_feedback.models import FeedbackResponse
from ..hikari_lessons.models import LessonUnlock
from ..hikari_models import DesafioHikariModelo
from .esquema import (Acerto, AulaAberta, Classificacao, Competidor, Desafio, DicaComprada, Equipe, Evento,
                      OndaLiberada, Resposta, Submissao)
from .pseudonimos import Conta, Pseudonimos

LOTE = 2000


class Janela:
    """O intervalo da prova e o relógio relativo a ela."""

    def __init__(self, execucao: CompetitionRun):
        self.inicio = execucao.starts_at
        self.fim = execucao.ends_at

    def segundos(self, momento: datetime) -> float:
        return round((momento - self.inicio).total_seconds(), 3)


def em_utc(momento: datetime) -> datetime:
    return momento.replace(tzinfo=timezone.utc)


def execucao(chave: str) -> CompetitionRun:
    encontrada = CompetitionRun.query.filter_by(key=chave).first()
    if encontrada is None:
        raise LookupError(f"Execução não encontrada: {chave}")
    if encontrada.starts_at is None or encontrada.ends_at is None:
        raise ValueError(f"A execução {chave} não tem início e fim registrados.")
    return encontrada


def contas_de_competidores() -> List[Conta]:
    competidores = Users.query.filter(Users.type == "user", Users.hidden.isnot(True), Users.banned.isnot(True))
    return [Conta(conta_id=pessoa.id, equipe_id=pessoa.team_id) for pessoa in competidores]


def _pre_requisitos(desafio: Challenges) -> List[int]:
    return list((desafio.requirements or {}).get("prerequisites") or [])


def _dificuldade(desafio_id: int):
    marca = Tags.query.filter(Tags.challenge_id == desafio_id, Tags.value.in_(DIFICULDADES)).first()
    return marca.value if marca else None


def _chave_na_biblioteca(desafio_id: int):
    entrada = (ChallengeLibraryEntry.query.filter_by(challenge_id=desafio_id)
               .order_by(ChallengeLibraryEntry.id.desc()).first())
    return entrada.challenge_key if entrada else None


def _traz_evidencia(desafio_id: int) -> bool:
    hikari = DesafioHikariModelo.query.filter_by(id=desafio_id).first()
    return bool(hikari and hikari.log_filename)


def desafios() -> Iterator[Desafio]:
    for desafio in Challenges.query.filter_by(state="visible").order_by(Challenges.id):
        dicas = Hints.query.filter_by(challenge_id=desafio.id).all()
        pre_requisitos = _pre_requisitos(desafio)
        yield Desafio(
            id=desafio.id, chave=_chave_na_biblioteca(desafio.id), nome=desafio.name,
            categoria=desafio.category, dificuldade=_dificuldade(desafio.id), valor=desafio.value,
            pre_requisitos=pre_requisitos, abre_na_largada=not pre_requisitos,
            traz_evidencia=_traz_evidencia(desafio.id),
            respostas_aceitas=Flags.query.filter_by(challenge_id=desafio.id).count(),
            dicas=len(dicas), custo_das_dicas=sum(dica.cost or 0 for dica in dicas))


def equipes(contas: List[Conta], pseudonimos: Pseudonimos) -> Iterator[Equipe]:
    for equipe_id, rotulo in sorted(pseudonimos.equipes.items(), key=lambda par: par[1]):
        yield Equipe(equipe=rotulo, integrantes=sum(conta.equipe_id == equipe_id for conta in contas))


def competidores(pseudonimos: Pseudonimos, contas: List[Conta]) -> Iterator[Competidor]:
    for conta in sorted(contas, key=lambda conta: pseudonimos.da_pessoa(conta.conta_id)):
        yield Competidor(pessoa=pseudonimos.da_pessoa(conta.conta_id), equipe=pseudonimos.da_equipe(conta.equipe_id))


def _na_janela(modelo, coluna, janela: Janela):
    return modelo.query.filter(coluna >= janela.inicio, coluna <= janela.fim).order_by(coluna).yield_per(LOTE)


def submissoes(janela: Janela, pseudonimos: Pseudonimos) -> Iterator[Submissao]:
    for envio in _na_janela(Submissions, Submissions.date, janela):
        if not pseudonimos.participa(envio.user_id):
            continue
        yield Submissao(em=em_utc(envio.date), segundos_de_prova=janela.segundos(envio.date),
                        pessoa=pseudonimos.da_pessoa(envio.user_id), equipe=pseudonimos.da_equipe(envio.team_id),
                        desafio_id=envio.challenge_id, correta=envio.type == "correct", resposta=envio.provided or "")


def acertos(janela: Janela, pseudonimos: Pseudonimos) -> Iterator[Acerto]:
    resolvidos = set()
    for acerto in _na_janela(Solves, Solves.date, janela):
        if not pseudonimos.participa(acerto.user_id):
            continue
        primeiro = acerto.challenge_id not in resolvidos
        resolvidos.add(acerto.challenge_id)
        yield Acerto(em=em_utc(acerto.date), segundos_de_prova=janela.segundos(acerto.date),
                     pessoa=pseudonimos.da_pessoa(acerto.user_id), equipe=pseudonimos.da_equipe(acerto.team_id),
                     desafio_id=acerto.challenge_id, primeiro_da_prova=primeiro)


def dicas_compradas(janela: Janela, pseudonimos: Pseudonimos) -> Iterator[DicaComprada]:
    for abertura in _na_janela(Unlocks, Unlocks.date, janela):
        if abertura.type != "hints" or not pseudonimos.participa(abertura.user_id):
            continue
        dica = Hints.query.filter_by(id=abertura.target).first()
        yield DicaComprada(em=em_utc(abertura.date), segundos_de_prova=janela.segundos(abertura.date),
                           pessoa=pseudonimos.da_pessoa(abertura.user_id),
                           equipe=pseudonimos.da_equipe(abertura.team_id),
                           desafio_id=dica.challenge_id, custo=dica.cost or 0)


def aulas_abertas(janela: Janela, pseudonimos: Pseudonimos, contas: List[Conta]) -> Iterator[AulaAberta]:
    equipe_de = {conta.conta_id: conta.equipe_id for conta in contas}
    for abertura in _na_janela(LessonUnlock, LessonUnlock.opened_at, janela):
        quem = abertura.opened_by_user_id
        if not pseudonimos.participa(quem):
            continue
        yield AulaAberta(em=em_utc(abertura.opened_at), segundos_de_prova=janela.segundos(abertura.opened_at),
                         pessoa=pseudonimos.da_pessoa(quem), equipe=pseudonimos.da_equipe(equipe_de.get(quem)),
                         desafio_id=abertura.challenge_id, ja_resolvido=abertura.already_solved)


def ondas(janela: Janela, pseudonimos: Pseudonimos) -> Iterator[OndaLiberada]:
    from CTFd.plugins.hikari_challenge.hikari_waves.models import WaveRelease

    for onda in _na_janela(WaveRelease, WaveRelease.released_at, janela):
        yield OndaLiberada(em=em_utc(onda.released_at), segundos_de_prova=janela.segundos(onda.released_at),
                           desafio_id=onda.challenge_id, equipe=pseudonimos.da_equipe(onda.team_id),
                           eventos=onda.event_count)


def eventos(chave: str, janela: Janela, pseudonimos: Pseudonimos) -> Iterator[Evento]:
    registros = (HikariActivity.query.filter(HikariActivity.competition_key == chave)
                 .order_by(HikariActivity.occurred_at).yield_per(LOTE))
    for registro in registros:
        if not pseudonimos.participa(registro.actor_id):
            continue
        yield Evento(em=em_utc(registro.occurred_at), segundos_de_prova=janela.segundos(registro.occurred_at),
                     evento=registro.event_type, pessoa=pseudonimos.da_pessoa(registro.actor_id),
                     equipe=pseudonimos.da_equipe(registro.team_id), alvo_tipo=registro.target_kind,
                     alvo_id=registro.target_id, carga=registro.payload or {})


def questionario(chave: str, janela: Janela, pseudonimos: Pseudonimos) -> Iterator[Resposta]:
    respostas = FeedbackResponse.query.filter_by(competition_key=chave).order_by(FeedbackResponse.submitted_at)
    for resposta in respostas:
        if not pseudonimos.participa(resposta.user_id):
            continue
        yield Resposta(em=em_utc(resposta.submitted_at), segundos_de_prova=janela.segundos(resposta.submitted_at),
                       pessoa=pseudonimos.da_pessoa(resposta.user_id),
                       equipe=pseudonimos.da_equipe(resposta.team_id), respostas=json.loads(resposta.payload))


def classificacao(modo: str, pseudonimos: Pseudonimos) -> Iterator[Classificacao]:
    rotulo = pseudonimos.da_equipe if modo == "teams" else pseudonimos.da_pessoa
    for posicao, linha in enumerate(get_standings(), start=1):
        conta = rotulo(linha.account_id)
        if conta is None:
            continue
        yield Classificacao(posicao=posicao, conta=conta, pontos=int(linha.score))
