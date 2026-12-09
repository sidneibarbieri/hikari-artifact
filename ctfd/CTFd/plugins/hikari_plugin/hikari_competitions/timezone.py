# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Operator-facing time conversion for competition schedules."""

from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

from babel.dates import format_date, format_datetime, get_timezone_name
from flask_babel import get_locale

from CTFd.plugins.hikari_plugin.settings import settings


def operator_time_zone() -> ZoneInfo:
    """Return the deployment time zone configured for schedule entry."""
    return ZoneInfo(settings().time_zone)


def parse_local_schedule(value: str) -> datetime:
    """Convert a datetime-local form value to a naive UTC timestamp."""
    local_time = datetime.strptime(value, "%Y-%m-%dT%H:%M")
    return local_time.replace(tzinfo=operator_time_zone()).astimezone(
        timezone.utc
    ).replace(tzinfo=None)


def format_schedule_time(value: datetime | None) -> str:
    """Render a stored UTC timestamp in the operator time zone."""
    if value is None:
        return "-"
    utc_time = value.replace(tzinfo=timezone.utc)
    return utc_time.astimezone(operator_time_zone()).strftime("%d/%m/%Y %H:%M")


def format_local_time(value: Optional[datetime]) -> Optional[str]:
    """Data e hora da instalação, no formato do idioma de quem lê."""
    if value is None:
        return None
    local_time = value.replace(tzinfo=timezone.utc).astimezone(operator_time_zone())
    return format_datetime(local_time, format="short", locale=get_locale())


def format_local_date(value: datetime) -> str:
    """A data por extenso, no fuso da instalação e no idioma de quem lê."""
    local_time = value.replace(tzinfo=timezone.utc).astimezone(operator_time_zone())
    return format_date(local_time.date(), format="long", locale=get_locale())


def time_zone_name() -> str:
    """O nome do fuso da instalação, no idioma de quem lê."""
    return get_timezone_name(operator_time_zone(), width="long", locale=get_locale())
