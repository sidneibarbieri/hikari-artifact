# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""How the build identity is handed out."""

from pydantic import BaseModel

from CTFd.plugins.hikari_plugin.hikari_license import LicenseStanding


class Build(BaseModel):
    """O produto, a marca sob a qual ele aparece, e a autorização de uso.

    Produto e marca são coisas distintas. O produto é a obra e não muda quando
    uma implantação recebe outra identidade visual; a marca é o que o
    competidor lê na tela. Separá-los é o que permite a mesma plataforma servir
    a clientes diferentes sem tocar em uma linha de código.
    """

    product: str
    brand: str
    author: str
    registration: str
    version: str
    reference_run: str
    reference_version: str
    license: LicenseStanding
