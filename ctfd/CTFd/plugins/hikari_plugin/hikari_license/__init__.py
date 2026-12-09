# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Atestação de licença: sob que autorização esta instância roda."""

from .dto import LicenseStanding, LicenseTerm
from .service import current_standing, refuses_new_competition, standing_on

__all__ = ["LicenseStanding", "LicenseTerm", "current_standing",
           "refuses_new_competition", "standing_on"]
