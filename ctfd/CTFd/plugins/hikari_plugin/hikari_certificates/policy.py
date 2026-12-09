# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Quem pode emitir o certificado, decidido sem tocar no banco."""

from flask_babel import lazy_gettext

from .dto import Elegibilidade, SituacaoDoParticipante

PENDENCIAS = (
    ("competicao_encerrada", lazy_gettext("The certificate becomes available after the competition closes.")),
    ("tem_equipe", lazy_gettext("The certificate names the team, and your account belongs to none.")),
    ("atuou_na_prova", lazy_gettext("There is no record of your activity during the competition: "
                                    "no challenge opened and no SIEM search.")),
    ("respondeu_questionario", lazy_gettext("Answer the competition questionnaire to unlock the certificate.")),
)


def elegibilidade(situacao: SituacaoDoParticipante) -> Elegibilidade:
    pendencias = [str(mensagem) for condicao, mensagem in PENDENCIAS if not getattr(situacao, condicao)]
    return Elegibilidade(pode_emitir=not pendencias, pendencias=pendencias)
