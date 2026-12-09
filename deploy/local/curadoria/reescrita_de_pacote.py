# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Reescreve o manifesto de um pacote e copia a evidência byte a byte.

Uma revisão de texto ou de classificação não pode tocar na evidência: se
tocasse, a solubilidade conferida deixaria de valer.
"""

import json
import zipfile
from pathlib import Path
from typing import Callable, Dict, List

MANIFESTO = "manifest.json"


def reescrever_manifesto(pacote: Path, destino: Path,
                         revisar: Callable[[Dict], List[str]]) -> List[str]:
    """Aplica ``revisar`` ao manifesto e grava o pacote novo; devolve o que mudou."""
    with zipfile.ZipFile(pacote) as entrada:
        manifesto = json.loads(entrada.read(MANIFESTO))
        alterados = revisar(manifesto)
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as saida:
            for item in entrada.infolist():
                conteudo = entrada.read(item.filename)
                if item.filename == MANIFESTO:
                    conteudo = json.dumps(manifesto, ensure_ascii=False, indent=2).encode("utf-8")
                saida.writestr(item, conteudo)
    return alterados
