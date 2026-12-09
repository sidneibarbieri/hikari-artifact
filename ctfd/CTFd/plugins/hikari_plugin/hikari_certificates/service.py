# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Lê a situação do participante e emite o certificado."""

import secrets
from datetime import datetime
from typing import Optional
from urllib.parse import urlsplit

from flask_babel import gettext, ngettext

from CTFd.models import Teams, db

from CTFd.plugins.hikari_plugin.hikari_activity.models import HikariActivity
from CTFd.plugins.hikari_plugin.hikari_competitions.dto import split_credits
from CTFd.plugins.hikari_plugin.hikari_competitions.models import CompetitionRun
from CTFd.plugins.hikari_plugin.hikari_competitions.timezone import format_local_date
from CTFd.plugins.hikari_plugin.hikari_competitions.window import run_on_display
from CTFd.plugins.hikari_plugin.hikari_feedback.models import FeedbackResponse

from CTFd.plugins.hikari_plugin.settings import settings

from .dto import Certificado, Emissor, NomeCompleto, SituacaoDoParticipante
from .models import ParticipationCertificate

# Abrir um desafio, responder ou buscar no SIEM é atuar na prova. Entrar na conta
# e sair, não.
ATUACAO = ("challenge.view", "challenge.attempt", "kibana.open", "kibana.query")


def execucao_do_certificado() -> Optional[CompetitionRun]:
    return run_on_display()


def atuou_na_prova(user, execucao: CompetitionRun) -> bool:
    if execucao.starts_at is None or execucao.ends_at is None:
        return False
    return db.session.query(
        HikariActivity.query.filter(
            HikariActivity.actor_id == user.id,
            HikariActivity.event_type.in_(ATUACAO),
            HikariActivity.occurred_at >= execucao.starts_at,
            HikariActivity.occurred_at <= execucao.ends_at,
        ).exists()
    ).scalar()


def situacao_de(user, execucao: Optional[CompetitionRun]) -> SituacaoDoParticipante:
    if execucao is None:
        return SituacaoDoParticipante(competicao_encerrada=False, tem_equipe=user.team_id is not None,
                                      atuou_na_prova=False, respondeu_questionario=False)
    respondeu = FeedbackResponse.query.filter_by(
        user_id=user.id, competition_key=execucao.key).first() is not None
    return SituacaoDoParticipante(
        competicao_encerrada=execucao.status == "finished",
        tem_equipe=user.team_id is not None,
        atuou_na_prova=atuou_na_prova(user, execucao),
        respondeu_questionario=respondeu,
    )


def certificado_de(user, execucao: CompetitionRun) -> Optional[ParticipationCertificate]:
    return ParticipationCertificate.query.filter_by(user_id=user.id, competition_key=execucao.key).first()


def novo_codigo() -> str:
    bruto = secrets.token_hex(6).upper()
    return "-".join(bruto[inicio:inicio + 4] for inicio in range(0, 12, 4))


def emitir(user, execucao: CompetitionRun, nome: NomeCompleto) -> ParticipationCertificate:
    """Emite ou corrige o nome; o código e o que foi copiado da prova não mudam."""
    registro = certificado_de(user, execucao)
    if registro is None:
        registro = ParticipationCertificate(
            code=novo_codigo(), user_id=user.id, competition_key=execucao.key,
            nickname=user.name, team_name=Teams.query.get(user.team_id).name,
            event_name=execucao.name, held_on=execucao.starts_at,
            duration_minutes=int((execucao.ends_at - execucao.starts_at).total_seconds() // 60),
            issued_at=datetime.utcnow())
        db.session.add(registro)
    registro.full_name = nome.valor
    db.session.commit()
    return registro


def por_codigo(codigo: str) -> Optional[ParticipationCertificate]:
    return ParticipationCertificate.query.filter_by(code=codigo.strip().upper()).first()


def duracao(minutos: int) -> str:
    """"6 horas", "45 minutos", "1 hora e 30 minutos"."""
    horas, resto = divmod(minutos, 60)
    em_horas = ngettext("%(num)d hour", "%(num)d hours", horas)
    em_minutos = ngettext("%(num)d minute", "%(num)d minutes", resto)
    if not horas:
        return em_minutos
    if not resto:
        return em_horas
    return gettext("%(horas)s and %(minutos)s", horas=em_horas, minutos=em_minutos)


def para_exibir(registro: ParticipationCertificate) -> Certificado:
    edicao = CompetitionRun.query.filter_by(key=registro.competition_key).first()
    return Certificado(
        codigo=registro.code, nome_completo=registro.full_name,
        equipe=registro.team_name, evento=registro.event_name,
        data=format_local_date(registro.held_on),
        duracao=duracao(registro.duration_minutes),
        emitido_em=format_local_date(registro.issued_at),
        realizacao=split_credits(edicao.organizers) if edicao else [],
        apoio=split_credits(edicao.supporters) if edicao else [])


def emissor_desta_instalacao(url_de_verificacao: str) -> Emissor:
    """Quem assina, pela configuração; onde conferir, pelo endereço em que a instalação responde."""
    configuracao = settings()
    return Emissor(nome=configuracao.certificate_issuer or gettext("Event organizers"),
                   instituicao=configuracao.certificate_institution,
                   endereco=urlsplit(url_de_verificacao).netloc)
