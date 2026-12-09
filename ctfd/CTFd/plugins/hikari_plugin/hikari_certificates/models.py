# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O certificado guarda o que dizia no dia em que foi emitido.

Equipe renomeada ou execução editada depois não podem mudar um documento que a
pessoa já entregou a alguém: por isso nome do evento, equipe e data ficam
copiados aqui, e a verificação pública lê esta linha, e não o estado atual.
"""

from datetime import datetime

from CTFd.models import db


class ParticipationCertificate(db.Model):
    __tablename__ = "hikari_participation_certificates"
    __table_args__ = (db.UniqueConstraint("user_id", "competition_key"),)

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(16), nullable=False, unique=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    competition_key = db.Column(db.String(64), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    nickname = db.Column(db.String(128), nullable=False)
    team_name = db.Column(db.String(128), nullable=False)
    event_name = db.Column(db.String(128), nullable=False)
    held_on = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    issued_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
