# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Dá aos administradores da prova a mesma conta de administrador no treino.

Lê "nome<TAB>e-mail<TAB>hash da senha" de cada administrador da prova e cria
quem ainda não existe no treino. O hash vai direto para a tabela: pelo modelo,
o CTFd o trataria como senha e o cifraria de novo. Assim a senha é a mesma da
prova, e o login com Google encontra a conta pelo e-mail.

Uso:  PYTHONPATH=/opt/CTFd python importar_administradores.py < lista.tsv

A lista chega pela entrada padrão, para os hashes não ficarem gravados no contêiner.
"""

import sys
from datetime import datetime
from typing import List, NamedTuple

from CTFd import create_app


class Administrador(NamedTuple):
    nome: str
    email: str
    senha_cifrada: str


def ler(texto: str) -> List[Administrador]:
    linhas = [linha.split("\t") for linha in texto.splitlines() if linha]
    return [Administrador(*campos) for campos in linhas]


def main(texto: str) -> None:
    app = create_app()
    with app.app_context():
        from CTFd.models import Users, db

        criados = 0
        for administrador in ler(texto):
            existe = Users.query.filter((Users.email == administrador.email) | (Users.name == administrador.nome)).first()
            if existe:
                continue
            db.session.execute(Users.__table__.insert().values(
                type="admin", name=administrador.nome, email=administrador.email,
                password=administrador.senha_cifrada, verified=True, hidden=True, banned=False,
                created=datetime.utcnow()))
            criados += 1
        db.session.commit()
        print(f"ADMINISTRADORES {criados} novo(s); "
              f"{Users.query.filter_by(type='admin').count()} administrador(es) no treino")


if __name__ == "__main__":
    main(sys.stdin.read())
