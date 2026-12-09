# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""As tabelas do Hikari: o arquivo de registros de um desafio e o próprio desafio.

Os nomes de tabela e coluna e a identidade polimórfica "hikari" estão gravados
nos bancos das edições; mudá-los exigiria migração.
"""

from CTFd.models import Challenges, db


class HikariFiles(db.Model):
    __tablename__ = "hikari_files"

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(128), unique=True, nullable=False)
    location = db.Column(db.String(1024))


class DesafioHikariModelo(Challenges):
    """Um desafio do CTFd que guarda os registros que a sua resolução libera."""

    __tablename__ = "hikari_challenges"
    __mapper_args__ = dict(polymorphic_identity="hikari")

    id = db.Column(db.Integer, db.ForeignKey(Challenges.id, ondelete="CASCADE"),
                   primary_key=True)
    logs_activated = db.Column(db.Boolean, nullable=True, default=False)
    log_filename = db.Column(db.String(128),
                             db.ForeignKey(HikariFiles.filename, ondelete="CASCADE"),
                             nullable=True)
    log_file = db.relationship(HikariFiles, backref=db.backref("hikari_challenges",
                                                               uselist=False, lazy="joined"))
