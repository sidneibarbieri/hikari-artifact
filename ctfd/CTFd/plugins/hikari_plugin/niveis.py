# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Os níveis de dificuldade: o valor gravado na etiqueta do desafio e o nome na tela."""

from typing import Dict

from flask_babel import lazy_gettext as _l

# Valores das etiquetas nos pacotes de desafios, iguais em toda instalação e idioma.
NIVEIS = ("Fácil", "Médio", "Difícil")
_NOMES = {"Fácil": _l("Easy"), "Médio": _l("Medium"), "Difícil": _l("Hard")}


def nome_do_nivel(nivel: str) -> str:
    """O nível no idioma de quem lê; uma etiqueta fora da lista passa como veio."""
    return str(_NOMES.get(nivel, nivel))


def nomes_dos_niveis() -> Dict[str, str]:
    return {nivel: nome_do_nivel(nivel) for nivel in NIVEIS}
