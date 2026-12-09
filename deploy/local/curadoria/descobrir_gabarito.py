# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Procura a consulta mais simples que produz a resposta esperada.

Escrever gabarito à mão para dezenas de desafios é lento e erra por detalhe de
esquema. Aqui o caminho é inverso: dada a resposta, procurar o campo e o filtro
que a isolam. O que sai é uma sugestão para revisão humana, não um veredito —
uma consulta que produz a resposta certa por acaso continua sendo uma consulta
errada, e só a leitura do enunciado diz se ela corresponde ao que foi perguntado.
"""

from collections import Counter
from typing import Dict, List, Optional, Tuple

MODOS_TESTADOS = ("topo", "raro", "unico", "primeiro", "ultimo", "cardinalidade")


def _valores(registros: List[Dict], campo: str) -> List[str]:
    return [str(registro[campo]).strip() for registro in registros
            if registro.get(campo) not in (None, "")]


def _resultado(registros: List[Dict], campo: str, modo: str) -> Optional[str]:
    valores = _valores(registros, campo)
    if not valores:
        return None
    if modo == "cardinalidade":
        return str(len(set(valores)))
    if modo == "primeiro":
        return valores[0]
    if modo == "ultimo":
        return valores[-1]
    if modo == "unico":
        distintos = set(valores)
        return distintos.pop() if len(distintos) == 1 else None
    contagem = Counter(valores).most_common()
    if modo == "topo":
        return contagem[0][0] if len(contagem) == 1 or contagem[0][1] != contagem[1][1] else None
    return contagem[-1][0] if len(contagem) == 1 or contagem[-1][1] != contagem[-2][1] else None


def _campos_candidatos(registros: List[Dict]) -> List[str]:
    return sorted({campo for registro in registros[:300] for campo in registro})


def _filtros_candidatos(registros: List[Dict], alvo: str, campo_alvo: str) -> List[Dict]:
    """Pares campo/valor comuns aos registros que contêm a resposta."""
    portadores = [registro for registro in registros
                  if alvo.lower() in str(registro.get(campo_alvo, "")).lower()]
    if not portadores:
        return []
    comuns = []
    for campo in _campos_candidatos(portadores):
        if campo == campo_alvo:
            continue
        valores = {str(registro.get(campo, "")).strip() for registro in portadores}
        if len(valores) == 1:
            unico = valores.pop()
            if unico and unico not in ("N/A", "None") and len(unico) < 60:
                comuns.append({campo: unico})
    return comuns[:12]


def procurar(registros: List[Dict], alvo: str) -> List[Tuple[str, str, Dict]]:
    """Devolve as combinações (campo, modo, filtro) que produzem a resposta."""
    achados = []
    for campo in _campos_candidatos(registros):
        for modo in MODOS_TESTADOS:
            if _resultado(registros, campo, modo) == alvo:
                achados.append((campo, modo, {}))
        for filtro in _filtros_candidatos(registros, alvo, campo):
            selecionados = [registro for registro in registros
                            if all(valor.lower() in str(registro.get(chave, "")).lower()
                                   for chave, valor in filtro.items())]
            for modo in MODOS_TESTADOS:
                if _resultado(selecionados, campo, modo) == alvo:
                    achados.append((campo, modo, filtro))
    return achados
