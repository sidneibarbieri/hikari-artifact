# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Converte o acervo de uma instalação em entradas de biblioteca parametrizáveis.

O acervo do RESEG 2026 nasceu vestido: quarenta e cinco dos cento e vinte e
cinco enunciados nomeiam a organização do setor em que a prova correu. Reusá-lo
noutro setor exige devolvê-lo ao estado neutro, trocando o nome próprio pelo
marcador que a curadoria preenche.

O encadeamento vem por identificador de desafio, que só vale dentro daquela
instalação. Aqui ele vira chave estável, que atravessa exportação e importação.
"""

import json
import re
from typing import Dict, List

from pydantic import BaseModel

from montar_biblioteca import chave_de

# As organizações que o acervo carrega hoje, e que voltam a ser marcador.
ORGANIZACOES_CONHECIDAS = ("Nauvex Financeira", "Brivalte Energia",
                           "Nauvex", "Brivalte")

MARCADOR_DA_ORGANIZACAO = "{{organizacao}}"


class DesafioDoAcervo(BaseModel):
    """Um desafio como a instalação o guarda."""

    id: int
    nome: str
    categoria: str
    valor: int
    descricao: str
    nivel: str
    flags: List[str]
    dicas: List[Dict] = []
    requisitos: Dict = {}
    onda: str = ""
    max_tentativas: int = 0


def neutralizar(texto: str) -> str:
    """Devolve o texto ao estado neutro, com a organização virando marcador.

    Os nomes compostos vêm primeiro para que "Nauvex Financeira" não vire
    "{{organizacao}} Financeira" pela troca do nome curto.
    """
    for organizacao in ORGANIZACOES_CONHECIDAS:
        texto = texto.replace(organizacao, MARCADOR_DA_ORGANIZACAO)
    # A troca do nome composto seguida da do curto deixaria marcador dobrado.
    return re.sub(r"(\{\{organizacao\}\}\s*)+", MARCADOR_DA_ORGANIZACAO + " ", texto).strip()


def sem_envelope(flag: str) -> str:
    achado = re.match(r"^\s*flag\{(.*)\}\s*$", flag, re.IGNORECASE | re.DOTALL)
    return achado.group(1) if achado else flag.strip()


def converter(acervo: List[DesafioDoAcervo]) -> List[Dict]:
    """Traduz o acervo em entradas de biblioteca, com chave no lugar do id."""
    chave_por_id = {desafio.id: chave_de(desafio.nome) for desafio in acervo}

    entradas = []
    for desafio in acervo:
        requisitos = (desafio.requisitos or {}).get("prerequisites") or []
        entradas.append({
            "key": chave_por_id[desafio.id],
            "name": desafio.nome,
            "category": desafio.categoria,
            "description": neutralizar(desafio.descricao),
            "flag": desafio.flags[0],
            "todas_as_flags": desafio.flags,
            "value": desafio.valor,
            "difficulty": desafio.nivel,
            "state": "visible",
            "prerequisites": [chave_por_id[identificador] for identificador in requisitos
                              if identificador in chave_por_id],
            "log_file": desafio.onda or None,
            "max_attempts": desafio.max_tentativas or 0,
            "hints": [{"content": neutralizar(dica["conteudo"]), "cost": dica.get("custo", 0)}
                      for dica in (desafio.dicas or [])],
        })
    return entradas


def carregar(caminho) -> List[DesafioDoAcervo]:
    registros = json.loads(caminho.read_text(encoding="utf-8"))
    return [DesafioDoAcervo(**{**registro,
                               "flags": registro.get("flags") or [],
                               "dicas": registro.get("dicas") or [],
                               "requisitos": registro.get("requisitos") or {},
                               "onda": registro.get("onda") or "",
                               "nivel": registro.get("nivel") or "Médio"})
            for registro in registros]
