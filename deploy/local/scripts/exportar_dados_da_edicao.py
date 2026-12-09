# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Exporta o pacote científico de uma edição. Roda dentro do contêiner do CTFd.

Uso:  PYTHONPATH=/opt/CTFd python exportar_dados_da_edicao.py --execucao <chave> --destino <pasta>
"""

import argparse
from pathlib import Path

from CTFd import create_app


def main() -> None:
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("--execucao", required=True, help="chave da execução, como brisa-ciberweek-2026")
    analisador.add_argument("--destino", required=True, type=Path, help="pasta onde gravar o pacote")
    argumentos = analisador.parse_args()
    argumentos.destino.mkdir(parents=True, exist_ok=True)
    with create_app().app_context():
        from CTFd.plugins.hikari_plugin.hikari_dataset import exportar

        print(f"PACOTE {exportar(argumentos.execucao, argumentos.destino)}")


if __name__ == "__main__":
    main()
