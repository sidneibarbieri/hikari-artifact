# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Extrai de um pacote as buscas que as soluções comentadas mandam digitar.

Cada lição mostra a busca de um de dois jeitos: numa linha recuada depois de
"busque:", ou entre crases quando o texto é corrido. A saída tem uma busca por
linha, em JSON, para o conferente que roda dentro do Kibana.
"""

import argparse
import json
import re
import zipfile
from pathlib import Path
from typing import Dict, Iterator

BUSCA_RECUADA = re.compile(r"busque:\n\n {4}(.+)")
BUSCA_ENTRE_CRASES = re.compile(r"`(event\.dataset:[^`]+)`")


def buscas_do_pacote(pacote: Path) -> Iterator[Dict[str, str]]:
    with zipfile.ZipFile(pacote) as arquivo:
        manifesto = json.loads(arquivo.read("manifest.json"))
    for desafio in manifesto["challenges"]:
        licao = desafio.get("lesson")
        if not licao:
            raise ValueError(f"Desafio sem solução comentada: {desafio['name']}")
        encontradas = (BUSCA_RECUADA.findall(licao["how_to_solve"])
                       + BUSCA_ENTRE_CRASES.findall(licao["how_to_solve"]))
        if not encontradas:
            raise ValueError(f"Solução comentada sem busca: {desafio['name']}")
        for kql in encontradas:
            yield {"desafio": desafio["name"], "kql": kql}


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--pacote", required=True, type=Path)
    for busca in buscas_do_pacote(argumentos.parse_args().pacote):
        print(json.dumps(busca, ensure_ascii=False))
