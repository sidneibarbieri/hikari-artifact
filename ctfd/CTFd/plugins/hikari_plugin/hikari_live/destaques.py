# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
"""Os destaques individuais e de equipe, no espírito de um campeonato profissional.

Premiam o que a caça ensina: pontuar, chegar antes, acertar sem chutar e abrir
caminho para todos. Nenhum premia tentativa e erro, que numa plataforma de ensino
seria incentivo a adivinhar a flag em vez de investigar. Cada destaque diz na
tela o critério que o define, e empates sem desempate honesto dividem a marca.
"""

from typing import Callable, Dict, List, Optional, Sequence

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
    return " e ".join([", ".join(pessoas[:-1]), pessoas[-1]]) if len(pessoas) > 1 else pessoas[0]


def _plural(quantidade: int, singular: str, plural: str) -> str:
    return f"{milhar(quantidade)} {singular if quantidade == 1 else plural}"


def maior_pontuacao(entradas: EntradasDosDestaques) -> Optional[Destaque]:
    """Quem mais pontuou, pelo desempate do placar: chegou antes à pontuação."""
    pontuaram = [pessoa for pessoa in entradas.competidores if pessoa.score > 0]
    if not pontuaram:
        return None
    primeiro = pontuaram[0]
    empatados = [pessoa.name for pessoa in pontuaram[1:] if pessoa.score == primeiro.score]
    nota = (f"Empate em pontos com {_nomes(empatados)}; à frente por ter chegado primeiro "
            "a essa pontuação.") if empatados else None
    return Destaque(chave="artilharia", titulo="Maior pontuação", criterio="maior pontuação individual",
                    nome=primeiro.name, equipe=entradas.equipe_de.get(primeiro.account_id),
                    valor=f"{milhar(primeiro.score)} pontos", nota=nota)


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
                    valor=f"{valor(recorde)}, cada um",
                    nota="Marca dividida: este critério não tem desempate.")


def pioneirismo(entradas: EntradasDosDestaques) -> Optional[Destaque]:
    return _recorde_dividido(
        entradas.primeiros_acertos, "primeiro", "Pioneirismo",
        "mais desafios resolvidos antes de qualquer outra equipe",
        lambda recorde: _plural(recorde, "desafio resolvido primeiro", "desafios resolvidos primeiro"))


def abertura_de_fases(entradas: EntradasDosDestaques) -> Optional[Destaque]:
    return _recorde_dividido(
        entradas.fases_abertas, "fase", "Abertura de fases",
        "mais fases da investigação liberadas para todas as equipes",
        lambda recorde: _plural(recorde, "fase aberta para todos", "fases abertas para todos"))


def _proporcao(precisao: TeamPrecision) -> float:
    return precisao.first_try / precisao.solved


def precisao(entradas: EntradasDosDestaques) -> Optional[Destaque]:
    """A equipe que mais resolve na primeira resposta, entre as que já resolveram o bastante."""
    elegiveis = [p for p in entradas.precisao_das_equipes if p.solved >= MINIMO_DE_DESAFIOS_PARA_A_PRECISAO]
    if not elegiveis:
        return None
    melhor = max(_proporcao(p) for p in elegiveis)
    lideres = sorted((p for p in elegiveis if _proporcao(p) == melhor), key=lambda p: p.name.lower())
    valor = f"{round(melhor * 100)}% na primeira resposta"
    if len(lideres) == 1:
        valor += f" ({lideres[0].first_try} de {lideres[0].solved} desafios)"
    return Destaque(chave="mira", titulo="Precisão",
                    criterio=f"maior proporção de desafios resolvidos na primeira resposta, entre equipes com "
                             f"{MINIMO_DE_DESAFIOS_PARA_A_PRECISAO} desafios ou mais",
                    nome=_nomes([p.name for p in lideres]), valor=valor,
                    nota="Marca dividida: este critério não tem desempate." if len(lideres) > 1 else None)


DESTAQUES = (maior_pontuacao, pioneirismo, precisao, abertura_de_fases)


def destaques_da_competicao(entradas: EntradasDosDestaques) -> List[Destaque]:
    return [destaque for destaque in (regra(entradas) for regra in DESTAQUES) if destaque is not None]
