# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""O aceite do termo: quem, qual versão do texto e quando."""

from datetime import datetime

from CTFd.models import db


class ConsentimentoDePesquisa(db.Model):
    """Uma linha por aceite. Um termo novo pede aceite novo, e o anterior fica."""

    __tablename__ = "hikari_research_consents"
    __table_args__ = (db.UniqueConstraint("user_id", "versao_do_termo", name="uq_hikari_consent_user_term"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    versao_do_termo = db.Column(db.String(16), nullable=False)
    aceito_em = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
