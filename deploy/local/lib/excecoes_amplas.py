# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Aponta o manipulador amplo que engole o erro, e só ele.

Capturar `Exception` não é o defeito; engolir é. Um bloco que desfaz o que
começou e relança torna a falha limpa — foi assim que a liberação de onda ficou
confiável, e reprová-lo ensinaria o operador a ignorar a conferência.

A diferença é invisível para uma expressão regular e óbvia para a árvore
sintática: basta perguntar se o corpo do manipulador relança.
"""

import ast
import sys
from pathlib import Path
from typing import Iterator, List, NamedTuple

AMPLAS = {"Exception", "BaseException"}


class Engolido(NamedTuple):
    arquivo: str
    linha: int
    excecao: str


def nome_da_excecao(manipulador: ast.ExceptHandler) -> str:
    """O nome do tipo capturado, ou vazio quando é um `except:` pelado."""
    alvo = manipulador.type
    if alvo is None:
        return "bare"
    if isinstance(alvo, ast.Name):
        return alvo.id
    return ""


def relanca(manipulador: ast.ExceptHandler) -> bool:
    """O manipulador deixa o erro subir, em vez de encerrá-lo aqui."""
    return any(isinstance(no, ast.Raise) for no in ast.walk(manipulador))


def manipuladores_amplos(arvore: ast.AST) -> Iterator[ast.ExceptHandler]:
    for no in ast.walk(arvore):
        if isinstance(no, ast.ExceptHandler) and nome_da_excecao(no) in AMPLAS | {"bare"}:
            yield no


def conferir(caminho: Path) -> List[Engolido]:
    arvore = ast.parse(caminho.read_text(encoding="utf-8"), filename=str(caminho))
    return [Engolido(str(caminho), no.lineno, nome_da_excecao(no) or "?")
            for no in manipuladores_amplos(arvore) if not relanca(no)]


def executar(caminhos: List[str]) -> int:
    engolidos = [achado for caminho in caminhos
                 for achado in conferir(Path(caminho))]
    for achado in engolidos:
        print(f"{achado.arquivo}:{achado.linha}: except {achado.excecao} sem relançar")
    return 1 if engolidos else 0


if __name__ == "__main__":
    sys.exit(executar(sys.argv[1:]))
