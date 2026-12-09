# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Os destaques individuais e de equipe, no espírito de um campeonato profissional.

Premiam o que a caça ensina: pontuar, chegar antes, acertar sem chutar e abrir
caminho para todos. Nenhum premia tentativa e erro, que numa plataforma de ensino
seria incentivo a adivinhar a flag em vez de investigar. Cada destaque diz na
tela o critério que o define, e empates sem desempate honesto dividem a marca.
"""

from typing import Callable, Dict, List, Optional, Sequence

from flask_babel import gettext, ngettext
from pydantic import BaseModel

from .dto import CompetitorCount, LiveStanding, TeamPrecision
from .numeros import milhar

MINIMO_DE_DESAFIOS_PARA_A_PRECISAO = 5


class Destaque(BaseModel):
    """Um prêmio da competição, com o critério e o número que o sustentam."""

    chave: str
    titulo: str
    criterio: str
    nome: str
    equipe: Optional[str] = None
    valor: str
    nota: Optional[str] = None


class EntradasDosDestaques(BaseModel):
    """O que os destaques leem do placar e do registro de submissões."""

    competidores: List[LiveStanding] = []
    equipe_de: Dict[int, str] = {}
    primeiros_acertos: List[CompetitorCount] = []
    precisao_das_equipes: List[TeamPrecision] = []
    fases_abertas: List[CompetitorCount] = []


def _nomes(pessoas: Sequence[str]) -> str:
    if len(pessoas) == 1:
        return pessoas[0]
    return gettext("%(primeiros)s and %(ultimo)s", primeiros=", ".join(pessoas[:-1]), ultimo=pessoas[-1])


def _marca_dividida() -> str:
    return gettext("Shared mark: this criterion has no tiebreak.")


def maior_pontuacao(entradas: EntradasDosDestaques) -> Optional[Destaque]:
    """Quem mais pontuou, pelo desempate do placar: chegou antes à pontuação."""
    pontuaram = [pessoa for pessoa in entradas.competidores if pessoa.em_disputa]
    if not pontuaram:
        return None
    primeiro = pontuaram[0]
    empatados = [pessoa.name for pessoa in pontuaram[1:] if pessoa.score == primeiro.score]
    nota = gettext("Tied on points with %(nomes)s; ahead for reaching that score first.",
                   nomes=_nomes(empatados)) if empatados else None
    return Destaque(chave="artilharia", titulo=gettext("Top score"), criterio=gettext("highest individual score"),
                    nome=primeiro.name, equipe=entradas.equipe_de.get(primeiro.account_id),
                    valor=ngettext("%(pontos)s point", "%(pontos)s points", primeiro.score,
                                   pontos=milhar(primeiro.score)),
                    nota=nota)


def _recorde_dividido(contagens: Sequence[CompetitorCount], chave: str, titulo: str, criterio: str,
                      valor: Callable[[int], str]) -> Optional[Destaque]:
    if not contagens:
        return None
    recorde = max(contagem.count for contagem in contagens)
    lideres = sorted((c for c in contagens if c.count == recorde), key=lambda c: c.name.lower())
    if len(lideres) == 1:
        return Destaque(chave=chave, titulo=titulo, criterio=criterio, nome=lideres[0].name,
                        equipe=lideres[0].team_name, valor=valor(recorde))
    return Destaque(chave=chave, titulo=titulo, criterio=criterio,
                    nome=_nomes([lider.name for lider in lideres]),
                    valor=gettext("%(valor)s each", valor=valor(recorde)),
                    nota=_marca_dividida())


def pioneirismo(entradas: EntradasDosDestaques) -> Optional[Destaque]:
    return _recorde_dividido(
        entradas.primeiros_acertos, "primeiro", gettext("Pioneering"),
        gettext("most challenges solved before any other team"),
        lambda recorde: ngettext("%(quantos)s challenge solved first", "%(quantos)s challenges solved first",
                                 recorde, quantos=milhar(recorde)))


def abertura_de_fases(entradas: EntradasDosDestaques) -> Optional[Destaque]:
    return _recorde_dividido(
        entradas.fases_abertas, "fase", gettext("Phase opening"),
        gettext("most investigation phases unlocked for every team"),
        lambda recorde: ngettext("%(quantos)s phase opened for everyone", "%(quantos)s phases opened for everyone",
                                 recorde, quantos=milhar(recorde)))


def _proporcao(precisao: TeamPrecision) -> float:
    return precisao.first_try / precisao.solved


def precisao(entradas: EntradasDosDestaques) -> Optional[Destaque]:
    """A equipe que mais resolve na primeira resposta, entre as que já resolveram o bastante."""
    elegiveis = [p for p in entradas.precisao_das_equipes if p.solved >= MINIMO_DE_DESAFIOS_PARA_A_PRECISAO]
    if not elegiveis:
        return None
    melhor = max(_proporcao(p) for p in elegiveis)
    lideres = sorted((p for p in elegiveis if _proporcao(p) == melhor), key=lambda p: p.name.lower())
    valor = gettext("%(taxa)s%% on the first answer", taxa=round(melhor * 100))
    if len(lideres) == 1:
        valor = gettext("%(valor)s (%(acertos)s of %(total)s challenges)", valor=valor,
                        acertos=lideres[0].first_try, total=lideres[0].solved)
    return Destaque(chave="mira", titulo=gettext("Precision"),
                    criterio=gettext("highest share of challenges solved on the first answer, among teams "
                                     "with %(minimo)s or more challenges",
                                     minimo=MINIMO_DE_DESAFIOS_PARA_A_PRECISAO),
                    nome=_nomes([p.name for p in lideres]), valor=valor,
                    nota=_marca_dividida() if len(lideres) > 1 else None)


DESTAQUES = (maior_pontuacao, pioneirismo, precisao, abertura_de_fases)


def destaques_da_competicao(entradas: EntradasDosDestaques) -> List[Destaque]:
    return [destaque for destaque in (regra(entradas) for regra in DESTAQUES) if destaque is not None]
