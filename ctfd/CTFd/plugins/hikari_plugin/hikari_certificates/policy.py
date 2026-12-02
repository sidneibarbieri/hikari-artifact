# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
"""Quem pode emitir o certificado, decidido sem tocar no banco."""

from .dto import Elegibilidade, SituacaoDoParticipante

PENDENCIAS = (
    ("competicao_encerrada", "O certificado fica disponível depois do encerramento da competição."),
    ("tem_equipe", "O certificado nomeia a equipe, e a sua conta não faz parte de nenhuma."),
    ("atuou_na_prova", "Não há registro da sua atuação durante a competição: nenhum desafio "
                       "aberto e nenhuma busca no SIEM."),
    ("respondeu_questionario", "Responda ao questionário da competição para liberar o certificado."),
)


def elegibilidade(situacao: SituacaoDoParticipante) -> Elegibilidade:
    pendencias = [mensagem for condicao, mensagem in PENDENCIAS if not getattr(situacao, condicao)]
    return Elegibilidade(pode_emitir=not pendencias, pendencias=pendencias)
