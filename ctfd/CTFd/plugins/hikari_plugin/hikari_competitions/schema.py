# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Forward-only schema updates for competition execution state.

Each entry names a column and the DDL that adds it. Columns already present are
skipped, so the routine is safe to run on every boot and on any age of install.
Listing them beats an early return on the first one: the second column added by
whoever comes next would silently never be created.
"""

from sqlalchemy import inspect, text

from CTFd.models import db

TABELA = "hikari_competition_runs"

COLUNAS_ESPERADAS = {
    "paused_remaining_seconds": "INTEGER NULL",
    # Quando a solução comentada de um desafio fica disponível nesta execução.
    "lesson_policy": "VARCHAR(16) NOT NULL DEFAULT 'after_end'",
    # Integrantes por equipe; nulo é sem limite.
    "team_size_limit": "INTEGER NULL",
    # Realização e apoio da edição, exibidos na capa, no placar e no pódio.
    "organizers": "VARCHAR(512) NULL",
    "supporters": "VARCHAR(512) NULL",
}


def ensure_competition_schema() -> None:
    """Add any execution column that this build expects and the base lacks."""
    inspector = inspect(db.engine)
    if TABELA not in set(inspector.get_table_names()):
        return

    presentes = {coluna["name"] for coluna in inspector.get_columns(TABELA)}
    faltantes = {nome: ddl for nome, ddl in COLUNAS_ESPERADAS.items()
                 if nome not in presentes}
    if not faltantes:
        return

    for nome, ddl in faltantes.items():
        db.session.execute(text(f"ALTER TABLE {TABELA} ADD COLUMN {nome} {ddl}"))
    db.session.commit()
