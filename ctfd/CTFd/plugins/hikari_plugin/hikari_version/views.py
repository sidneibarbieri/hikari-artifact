# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""One route that answers "what is running here?" without a shell."""

from flask import jsonify


def register(blueprint: object) -> None:
    """Attach the build identity route to the Hikari blueprint."""
    blueprint.add_url_rule(
        "/hikari/versao",
        endpoint="hikari_version",
        view_func=read_build,
        methods=["GET"],
    )


def read_build():
    """The build identity, readable by an operator and by a deploy check."""
    from . import current

    return jsonify(current().dict())
