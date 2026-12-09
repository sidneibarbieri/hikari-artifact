# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O que a tela de premiação anuncia, decidido fora do template.

A tela é projetada para uma plateia e fotografada. Um erro nela não fica na
tela: vira a foto do evento. Por isso a decisão do que dizer — se já é
resultado, quem subiu ao pódio, por quanto venceu — mora aqui, onde pode ser
testada, e o template só desenha.
"""

from typing import List, Optional

from flask_babel import gettext, ngettext
from pydantic import BaseModel

from .destaques import Destaque, EntradasDosDestaques, destaques_da_competicao
from .dto import LiveBoard, LiveStanding
from .numeros import milhar

LUGARES_NO_PODIO = 3
SITUACOES_EM_DISPUTA = ("running", "paused")


class Anuncio(BaseModel):
    """Como a tela se apresenta, conforme o estado da execução."""

    rotulo: str
    final: bool
    mostra_classificacao: bool


class Podio(BaseModel):
    anuncio: Anuncio
    degraus: List[LiveStanding]
    desfecho: Optional[str] = None
    destaques: List[Destaque] = []


def anuncio_para(situacao: Optional[str]) -> Anuncio:
    """Antes do encerramento não há resultado, e a tela não pode dizer que há."""
    if situacao == "finished":
        return Anuncio(rotulo=gettext("Final result"), final=True, mostra_classificacao=True)
    if situacao in SITUACOES_EM_DISPUTA:
        return Anuncio(rotulo=gettext("Partial ranking"), final=False, mostra_classificacao=True)
    return Anuncio(rotulo=gettext("The competition has not started yet"), final=False,
                   mostra_classificacao=False)


def desfecho_entre(degraus: List[LiveStanding], final: bool) -> Optional[str]:
    """A frase que a plateia quer ouvir e que um pódio sozinho não dá.

    O empate em pontos é decidido por quem chegou antes àquela pontuação, e a
    frase diz isso. "Venceu por 0 pontos de vantagem" é o tipo de erro que só
    aparece no dia, na frente de todos.
    """
    if len(degraus) < 2:
        return None
    primeiro, segundo = degraus[0], degraus[1]
    vantagem = primeiro.score - segundo.score
    nomes = {"primeiro": primeiro.name, "segundo": segundo.name}
    if vantagem > 0 and final:
        return ngettext("%(primeiro)s won by %(pontos)s point over %(segundo)s.",
                        "%(primeiro)s won by %(pontos)s points over %(segundo)s.",
                        vantagem, pontos=milhar(vantagem), **nomes)
    if vantagem > 0:
        return ngettext("%(primeiro)s leads by %(pontos)s point over %(segundo)s.",
                        "%(primeiro)s leads by %(pontos)s points over %(segundo)s.",
                        vantagem, pontos=milhar(vantagem), **nomes)
    if final:
        return gettext("%(primeiro)s and %(segundo)s tied at %(pontos)s points; %(primeiro)s ranks "
                       "ahead for reaching that score first.", pontos=milhar(primeiro.score), **nomes)
    return gettext("%(primeiro)s and %(segundo)s are tied at %(pontos)s points; %(primeiro)s ranks "
                   "ahead for reaching that score first.", pontos=milhar(primeiro.score), **nomes)


def montar_podio(board: LiveBoard, situacao: Optional[str],
                 entradas: Optional[EntradasDosDestaques] = None) -> Podio:
    """Sobe ao pódio só quem pontuou, e só depois que a disputa começou."""
    anuncio = anuncio_para(situacao)
    if not anuncio.mostra_classificacao:
        return Podio(anuncio=anuncio, degraus=[])
    pontuaram = [equipe for equipe in board.team_standings if equipe.em_disputa]
    degraus = pontuaram[:LUGARES_NO_PODIO]
    return Podio(anuncio=anuncio, degraus=degraus,
                 desfecho=desfecho_entre(degraus, anuncio.final),
                 destaques=destaques_da_competicao(entradas or EntradasDosDestaques()))
