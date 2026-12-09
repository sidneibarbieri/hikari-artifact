# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O registro de cada onda que caiu: quando, quanto e por mérito de quem.

A marca `logs_activated` só diz se a onda já caiu, e é ela que impede a segunda
injeção. Este registro existe para contar a história da prova — o placar ao vivo
anuncia a fase nova, quem a abriu e quantos eventos entraram no SIEM — e nunca
decide nada sobre a liberação.
"""

from datetime import datetime

from CTFd.models import db


class WaveRelease(db.Model):
    __tablename__ = "hikari_wave_releases"

    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey("challenges.id", ondelete="CASCADE"),
                             nullable=False, unique=True)
    # Vazio nas ondas da largada, que não dependem de ninguém.
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    event_count = db.Column(db.Integer, nullable=False)
    released_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
