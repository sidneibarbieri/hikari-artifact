# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
"""Certificado de participação: emitido depois da prova, a quem atuou nela e respondeu o questionário."""

from .models import ParticipationCertificate
from .views import register

__all__ = ["ParticipationCertificate", "register"]
