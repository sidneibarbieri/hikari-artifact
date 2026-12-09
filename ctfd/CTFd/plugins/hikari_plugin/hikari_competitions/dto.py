# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Validated data shapes for competition execution commands."""

import re
from typing import Optional

from flask_babel import gettext
from pydantic import BaseModel, root_validator, validator


_KEY_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")

MINIMUM_NAME_LENGTH = 3
MAXIMUM_NAME_LENGTH = 128
MINIMUM_DURATION_MINUTES = 15
MAXIMUM_DURATION_MINUTES = 7 * 24 * 60
SCORING_MODES = {"teams", "users"}


class DurationInput(BaseModel):
    """A duration stated as hours and minutes.

    Asking for a total turns a five and a half hour competition into an
    arithmetic problem to be solved under pressure. Every rejection here is
    read by a person deciding what to type next, so each message says what is
    wrong and what to do about it.
    """

    duration_hours: int
    duration_minutes: int

    @property
    def total_minutes(self) -> int:
        return self.duration_hours * 60 + self.duration_minutes

    @validator("duration_hours", "duration_minutes", pre=True)
    def validate_duration_part(cls, value: object) -> int:
        text = str(value).strip()
        if not text.isdigit():
            raise ValueError(gettext("Enter the duration using only numbers for hours and minutes"))
        return int(text)

    @root_validator
    def validate_total_duration(cls, values: dict) -> dict:
        hours = values.get("duration_hours")
        minutes = values.get("duration_minutes")
        if hours is None or minutes is None:
            return values

        if minutes > 59:
            raise ValueError(gettext("Minutes go from 0 to 59. For a whole hour, use the hours field"))

        total = hours * 60 + minutes
        if total < MINIMUM_DURATION_MINUTES:
            raise ValueError(gettext("The competition must last at least %(minimo)s minutes",
                                     minimo=MINIMUM_DURATION_MINUTES))
        if total > MAXIMUM_DURATION_MINUTES:
            raise ValueError(gettext("The competition can last at most seven days"))
        return values


MAXIMUM_TEAM_SIZE = 100


class TeamSizeInput(BaseModel):
    """Quantas pessoas cabem numa equipe. Campo vazio é sem limite."""

    team_size_limit: Optional[int] = None

    @validator("team_size_limit", pre=True, always=True)
    def validate_team_size_limit(cls, value: object) -> Optional[int]:
        text = "" if value is None else str(value).strip()
        if not text:
            return None
        if not text.isdigit():
            raise ValueError(gettext("Enter the member limit as a whole number, "
                                     "or leave it blank for no limit"))
        limit = int(text)
        if not 1 <= limit <= MAXIMUM_TEAM_SIZE:
            raise ValueError(gettext("The member limit goes from 1 to %(maximo)s",
                                     maximo=MAXIMUM_TEAM_SIZE))
        return limit


MAXIMUM_CREDIT_NAMES = 8
MAXIMUM_CREDIT_NAME_LENGTH = 60
CREDIT_SEPARATOR = "; "


def split_credits(text: Optional[str]) -> list[str]:
    """Os nomes guardados numa coluna de créditos, na ordem em que foram dados."""
    return [nome.strip() for nome in re.split(r"[;\n]", text or "") if nome.strip()]


class CreditsInput(BaseModel):
    """Quem realiza e quem apoia uma edição. Campos vazios não exibem nada."""

    organizers: list[str] = []
    supporters: list[str] = []

    @validator("organizers", "supporters", pre=True, always=True)
    def validate_names(cls, value: object) -> list[str]:
        nomes = split_credits(value if isinstance(value, str) else None)
        if len(nomes) > MAXIMUM_CREDIT_NAMES:
            raise ValueError(gettext("List at most %(maximo)s institutions in each field",
                                     maximo=MAXIMUM_CREDIT_NAMES))
        longos = [nome for nome in nomes if len(nome) > MAXIMUM_CREDIT_NAME_LENGTH]
        if longos:
            raise ValueError(gettext("Shorten “%(nome)s” to at most %(maximo)s characters",
                                     nome=longos[0], maximo=MAXIMUM_CREDIT_NAME_LENGTH))
        return nomes

    @staticmethod
    def stored(nomes: list[str]) -> Optional[str]:
        return CREDIT_SEPARATOR.join(nomes) or None


class CompetitionDraft(DurationInput, TeamSizeInput):
    """Input required to create a competition execution."""

    key: str
    name: str
    scoring_mode: str

    @validator("key")
    def validate_key(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not _KEY_PATTERN.fullmatch(normalized):
            raise ValueError(gettext("Use 3 to 64 characters: lowercase letters, numbers and hyphens"))
        return normalized

    @validator("name")
    def validate_name(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < MINIMUM_NAME_LENGTH:
            raise ValueError(gettext("The name needs at least %(minimo)s characters",
                                     minimo=MINIMUM_NAME_LENGTH))
        if len(normalized) > MAXIMUM_NAME_LENGTH:
            raise ValueError(gettext("The name can have at most %(maximo)s characters",
                                     maximo=MAXIMUM_NAME_LENGTH))
        return normalized

    @validator("scoring_mode")
    def validate_scoring_mode(cls, value: str) -> str:
        if value not in SCORING_MODES:
            raise ValueError(gettext("Choose a format: teams or individual competitors"))
        return value
