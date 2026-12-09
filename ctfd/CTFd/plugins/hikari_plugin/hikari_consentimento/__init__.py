# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Termo de consentimento para pesquisa, exigido de quem compete."""

from .models import ConsentimentoDePesquisa
from .views import register

__all__ = ["ConsentimentoDePesquisa", "register"]
