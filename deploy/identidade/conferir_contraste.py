# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Confere o contraste da paleta do Hikari contra o mínimo do WCAG 2.1 AA.

Lê os valores de tokens.css e mede cada par de texto sobre fundo que a
interface usa. Sai com erro e lista os pares abaixo do mínimo.

    python3 deploy/identidade/conferir_contraste.py caminho/para/tokens.css
"""
import re
import sys
from pathlib import Path
from typing import Dict, List

from pydantic import BaseModel

TEXTO_COMUM = 4.5

FUNDOS = ("bg", "surface", "surface-2", "surface-3")
TEXTOS_SOBRE_FUNDOS = (
    "text", "text-soft", "text-muted", "text-dim", "primary", "primary-strong",
    "accent", "info", "success", "warning", "danger",
)


class Par(BaseModel):
    texto: str
    fundo: str
    minimo: float


class Medida(BaseModel):
    par: Par
    razao: float

    @property
    def aprovada(self) -> bool:
        return self.razao >= self.par.minimo


def ler_cores(tokens: Path) -> Dict[str, str]:
    padrao = re.compile(r"--hikari-([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\s*;")
    return {nome: valor for nome, valor in padrao.findall(tokens.read_text())}


def luminancia(cor: str) -> float:
    canais = [int(cor[posicao:posicao + 2], 16) / 255 for posicao in (1, 3, 5)]
    lineares = [canal / 12.92 if canal <= 0.03928 else ((canal + 0.055) / 1.055) ** 2.4 for canal in canais]
    return 0.2126 * lineares[0] + 0.7152 * lineares[1] + 0.0722 * lineares[2]


def razao_de_contraste(primeira: str, segunda: str) -> float:
    clara, escura = sorted((luminancia(primeira), luminancia(segunda)), reverse=True)
    return (clara + 0.05) / (escura + 0.05)


def pares_exigidos() -> List[Par]:
    pares = [Par(texto=texto, fundo=fundo, minimo=TEXTO_COMUM) for texto in TEXTOS_SOBRE_FUNDOS for fundo in FUNDOS]
    pares.append(Par(texto="on-primary", fundo="primary", minimo=TEXTO_COMUM))
    pares.append(Par(texto="bg", fundo="danger", minimo=TEXTO_COMUM))
    return pares


def medir(cores: Dict[str, str], par: Par) -> Medida:
    return Medida(par=par, razao=razao_de_contraste(cores[par.texto], cores[par.fundo]))


def main(tokens: Path) -> None:
    cores = ler_cores(tokens)
    medidas = [medir(cores, par) for par in pares_exigidos()]
    reprovadas = [medida for medida in medidas if not medida.aprovada]
    for medida in reprovadas:
        print(f"FAIL: {medida.par.texto} sobre {medida.par.fundo}: {medida.razao:.2f} < {medida.par.minimo}")
    if reprovadas:
        sys.exit(1)
    menor = min(medidas, key=lambda medida: medida.razao / medida.par.minimo)
    print(f"PASS: {len(medidas)} pares no mínimo WCAG AA; o mais justo é "
          f"{menor.par.texto} sobre {menor.par.fundo} ({menor.razao:.2f})")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
