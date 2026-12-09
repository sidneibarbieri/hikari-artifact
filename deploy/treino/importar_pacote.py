# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Importa um pacote da biblioteca ao lado dos desafios já instalados.

Roda dentro do contêiner do CTFd, antes de a execução abrir: a biblioteca recusa
importar com prova agendada ou em andamento.

Uso:  PYTHONPATH=/opt/CTFd python importar_pacote.py <pacote.zip>
"""

import sys
from pathlib import Path

from werkzeug.datastructures import FileStorage

from CTFd import create_app


def main(caminho: Path) -> None:
    with create_app().app_context():
        from CTFd.models import Users
        from CTFd.plugins.hikari_plugin.hikari_challenge_library.service import import_library

        administrador = Users.query.filter_by(type="admin").order_by(Users.id).first()
        with caminho.open("rb") as arquivo:
            importado = import_library(FileStorage(arquivo, filename=caminho.name), administrador.id)
        print(f"IMPORTADO {importado.package_key}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
