# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Números como a plateia lê: separador de milhar do idioma de quem lê."""

from babel.numbers import format_decimal
from flask_babel import get_locale


def milhar(valor: int) -> str:
    return format_decimal(valor, locale=get_locale())
