# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Deriva a resposta de um desafio a partir da telemetria, e só dela.

Um gabarito declara a consulta que a dica do próprio desafio manda fazer. Se ela
não produz a flag cadastrada, o desafio é insolúvel pelo caminho que a prova
oferece — e essa é a denúncia mais forte que uma curadoria produz.

Os modos cobrem o que as perguntas realmente pedem: o valor mais frequente, o
único, o mais raro, quantos distintos existem, o primeiro e o último na ordem
dos eventos, e o trecho que se extrai de dentro de um campo.
"""

import re
from collections import Counter
from typing import Callable, Dict, List, Optional

from pydantic import BaseModel


class Conferencia(BaseModel):
    """A consulta que justifica a resposta de um desafio."""

    conjunto: str
    modo: str
    campo: Optional[str] = None
    filtro: Dict[str, str] = {}
    # Para `contem` e `extraido`: o que procurar dentro do campo.
    padrao: Optional[str] = None


def _casa(registro: Dict, filtro: Dict[str, str]) -> bool:
    """O registro atende a todos os pares do filtro, por conteúdo."""
    for campo, esperado in filtro.items():
        valor = str(registro.get(campo, ""))
        if esperado.lower() not in valor.lower():
            return False
    return True


def _selecionados(registros: List[Dict], conferencia: Conferencia) -> List[Dict]:
    return [registro for registro in registros if _casa(registro, conferencia.filtro)]


def _valores(selecionados: List[Dict], campo: str) -> List[str]:
    return [str(registro[campo]).strip() for registro in selecionados
            if registro.get(campo) not in (None, "")]


def _topo(valores: List[str]) -> Optional[str]:
    """O valor mais frequente, ou nada quando há empate no topo."""
    if not valores:
        return None
    contagem = Counter(valores).most_common(2)
    if len(contagem) > 1 and contagem[0][1] == contagem[1][1]:
        return None
    return contagem[0][0]


def _raro(valores: List[str]) -> Optional[str]:
    if not valores:
        return None
    contagem = Counter(valores).most_common()
    if len(contagem) > 1 and contagem[-1][1] == contagem[-2][1]:
        return None
    return contagem[-1][0]


def _unico(valores: List[str]) -> Optional[str]:
    distintos = set(valores)
    return distintos.pop() if len(distintos) == 1 else None


def _extraido(selecionados: List[Dict], campo: str, padrao: str) -> Optional[str]:
    """O primeiro trecho que o padrão captura dentro do campo."""
    expressao = re.compile(padrao)
    for registro in selecionados:
        achado = expressao.search(str(registro.get(campo, "")))
        if achado:
            return achado.group(1) if achado.groups() else achado.group(0)
    return None


def _contagem_de_unicos(valores: List[str]) -> str:
    """Quantos valores aparecem uma única vez — os solitários do conjunto."""
    contagem = Counter(valores)
    return str(sum(1 for quantos in contagem.values() if quantos == 1))


def _contagem_do_topo(valores: List[str]) -> Optional[str]:
    """Quantas vezes o valor mais frequente aparece.

    Serve à pergunta que trata o empate como assunto, e não como defeito: dois
    valores empatados no topo dão a mesma contagem, então a resposta é única
    mesmo quando o vencedor não é.
    """
    if not valores:
        return None
    return str(Counter(valores).most_common(1)[0][1])


def _extraido_topo(selecionados: List[Dict], campo: str, padrao: str) -> Optional[str]:
    """O trecho mais frequente entre todos os que o padrão captura."""
    expressao = re.compile(padrao)
    achados = [encontrado for registro in selecionados
               for encontrado in expressao.findall(str(registro.get(campo, "")))]
    return _topo([str(achado) for achado in achados])


MODOS: Dict[str, Callable] = {
    "topo": lambda sel, conf: _topo(_valores(sel, conf.campo)),
    "raro": lambda sel, conf: _raro(_valores(sel, conf.campo)),
    "unico": lambda sel, conf: _unico(_valores(sel, conf.campo)),
    "primeiro": lambda sel, conf: next(iter(_valores(sel, conf.campo)), None),
    "ultimo": lambda sel, conf: (_valores(sel, conf.campo) or [None])[-1],
    "cardinalidade": lambda sel, conf: str(len(set(_valores(sel, conf.campo)))),
    "contagem": lambda sel, conf: str(len(sel)),
    "extraido": lambda sel, conf: _extraido(sel, conf.campo, conf.padrao),
    "extraido_topo": lambda sel, conf: _extraido_topo(sel, conf.campo, conf.padrao),
    "contagem_de_unicos": lambda sel, conf: _contagem_de_unicos(_valores(sel, conf.campo)),
    "contagem_do_topo": lambda sel, conf: _contagem_do_topo(_valores(sel, conf.campo)),
}


def resolver(registros: List[Dict], conferencia: Conferencia) -> Optional[str]:
    """A resposta que a consulta declarada produz sobre estes eventos."""
    if conferencia.modo not in MODOS:
        raise ValueError(f"Modo desconhecido: {conferencia.modo}. "
                         f"Disponíveis: {', '.join(sorted(MODOS))}")
    return MODOS[conferencia.modo](_selecionados(registros, conferencia), conferencia)
