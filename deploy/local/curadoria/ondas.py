# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Quando cada desafio abre em relação às ondas, pela regra da própria plataforma.

A onda cai quando todos os pré-requisitos dela estão resolvidos
(`hikari_waves.release.liberar_ondas_para`). Um desafio abre depois de uma onda
quando, para chegar a ele, é preciso ter resolvido os pré-requisitos dela. O
estado da instalação — ondas já marcadas como liberadas ou não — não entra na
conta, para que a verificação dê o mesmo resultado antes e depois da largada.
"""

import json
from typing import Dict, FrozenSet, List, Set


def pre_requisitos(desafio) -> Set[int]:
    bruto = desafio.requirements or {}
    if isinstance(bruto, str):
        bruto = json.loads(bruto)
    return set(bruto.get("prerequisites") or [])


def ancestrais(desafio_id: int, requisitos: Dict[int, Set[int]]) -> Set[int]:
    """Tudo o que precisa estar resolvido para o desafio abrir."""
    vistos: Set[int] = set()
    pendentes = list(requisitos.get(desafio_id, ()))
    while pendentes:
        atual = pendentes.pop()
        if atual not in vistos:
            vistos.add(atual)
            pendentes.extend(requisitos.get(atual, ()))
    return vistos


class MapaDeOndas:
    """Os portões das ondas que não caem na largada, e o caminho até cada desafio."""

    def __init__(self, desafios: List, ondas: List) -> None:
        self.requisitos = {desafio.id: pre_requisitos(desafio) for desafio in desafios}
        self.portoes: List[FrozenSet[int]] = [
            frozenset(pre_requisitos(onda)) for onda in ondas if pre_requisitos(onda)]

    def abre_depois_de_uma_onda(self, desafio_id: int) -> bool:
        caminho = ancestrais(desafio_id, self.requisitos)
        return any(portao <= caminho for portao in self.portoes)


def mapa_da_instalacao() -> MapaDeOndas:
    """Lido da plataforma; exige contexto de aplicação."""
    from CTFd.models import Challenges
    from CTFd.plugins.hikari_plugin import hikari_models

    modelo = hikari_models.DesafioHikariModelo
    ondas = modelo.query.filter(modelo.log_filename.isnot(None)).all()
    return MapaDeOndas(Challenges.query.all(), ondas)
