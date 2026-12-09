# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Persistent state for a competition execution in this deployment."""

from datetime import datetime

from CTFd.models import db


class CompetitionRun(db.Model):
    """One scheduled or completed execution in an isolated deployment."""

    __tablename__ = "hikari_competition_runs"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(64), nullable=False, unique=True, index=True)
    name = db.Column(db.String(128), nullable=False)
    scoring_mode = db.Column(db.String(16), nullable=False)
    status = db.Column(db.String(16), nullable=False, default="draft", index=True)
    duration_minutes = db.Column(db.Integer, nullable=False)
    paused_remaining_seconds = db.Column(db.Integer, nullable=True)
    # Quando a solução comentada de um desafio abre nesta execução. O padrão
    # vive no banco, e não só no Python: a tabela nasce do modelo numa
    # instalação nova, e sem `server_default` qualquer INSERT em SQL que não
    # nomeie a coluna falharia por falta de valor.
    lesson_policy = db.Column(db.String(16), nullable=False,
                              default="after_end", server_default="after_end")
    # Quantas pessoas cabem numa equipe nesta execução. Vazio é sem limite: uma
    # competição nacional pode não limitar, e um evento interno limitar a cinco.
    team_size_limit = db.Column(db.Integer, nullable=True)
    # Quem realiza e quem apoia esta edição, nomes separados por "; ". Um
    # evento de Estado mostra essas instituições na capa, no telão e no pódio.
    organizers = db.Column(db.String(512), nullable=True)
    supporters = db.Column(db.String(512), nullable=True)
    starts_at = db.Column(db.DateTime, nullable=True, index=True)
    ends_at = db.Column(db.DateTime, nullable=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
