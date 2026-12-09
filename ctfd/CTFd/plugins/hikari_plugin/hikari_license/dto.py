# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O que a instância declara sobre a própria autorização de uso."""

from typing import Optional

from pydantic import BaseModel

# i18n: fora da tela — código de situação lido pela API de versão
SEM_LICENCA = "sem licença declarada"
VIGENTE = "vigente"
A_VENCER = "a vencer"
VENCIDA = "vencida"


class LicenseTerm(BaseModel):
    """O instrumento: quem detém, quem está autorizado, até quando."""

    holder: str
    licensed_to: str
    valid_until: Optional[str] = None


class LicenseStanding(BaseModel):
    """A situação da autorização hoje, como a instância a declara."""

    holder: str
    licensed_to: str
    valid_until: Optional[str] = None
    status: str
    days_remaining: Optional[int] = None

    @property
    def is_in_force(self) -> bool:
        return self.status in (VIGENTE, A_VENCER)
