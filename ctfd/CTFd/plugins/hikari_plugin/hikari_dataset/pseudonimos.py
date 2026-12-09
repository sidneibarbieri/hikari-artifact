# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Rótulos opacos para equipes e pessoas, os mesmos em todas as tabelas do pacote.

Equipes são E01, E02… por tamanho decrescente; pessoas são C001, C002… na ordem
das equipes. A regra é determinística: exportar a mesma edição duas vezes gera
os mesmos rótulos. Quem fica fora do mapa (administrador, conta oculta ou
banida) não é sujeito da pesquisa e não entra no pacote.
"""

from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence


@dataclass(frozen=True)
class Conta:
    conta_id: int
    equipe_id: Optional[int]


@dataclass(frozen=True)
class Pseudonimos:
    equipes: Dict[int, str]
    pessoas: Dict[int, str]

    def da_equipe(self, equipe_id: Optional[int]) -> Optional[str]:
        return self.equipes.get(equipe_id) if equipe_id is not None else None

    def da_pessoa(self, conta_id: Optional[int]) -> Optional[str]:
        return self.pessoas.get(conta_id) if conta_id is not None else None

    def participa(self, conta_id: Optional[int]) -> bool:
        return conta_id in self.pessoas


def _rotulos_das_equipes(contas: Sequence[Conta]) -> Dict[int, str]:
    tamanhos = Counter(conta.equipe_id for conta in contas if conta.equipe_id is not None)
    ordem = sorted(tamanhos, key=lambda equipe_id: (-tamanhos[equipe_id], equipe_id))
    return {equipe_id: f"E{posicao:02d}" for posicao, equipe_id in enumerate(ordem, start=1)}


def _rotulos_das_pessoas(contas: Sequence[Conta], equipes: Dict[int, str]) -> Dict[int, str]:
    def ordem(conta: Conta):
        return (equipes.get(conta.equipe_id, "~"), conta.conta_id)

    ordenadas: List[Conta] = sorted(contas, key=ordem)
    return {conta.conta_id: f"C{posicao:03d}" for posicao, conta in enumerate(ordenadas, start=1)}


def atribuir(contas: Sequence[Conta]) -> Pseudonimos:
    equipes = _rotulos_das_equipes(contas)
    return Pseudonimos(equipes=equipes, pessoas=_rotulos_das_pessoas(contas, equipes))
