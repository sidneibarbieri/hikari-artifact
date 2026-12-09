# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Prepara a instância de treino para a turma do minicurso.

Roda dentro do contêiner do CTFd da instância de treino, depois que os pacotes
do minicurso foram instalados. Abre o cadastro como na prova, por formulário ou
pelo Google, e por equipes de até 5 pessoas: cada pessoa cria a conta e a
equipe na hora, os mesmos gestos que fará na Arena. Dá a cada equipe nova
pontos iniciais para abrir as dicas pagas, ordena os desafios por caso e abre
uma execução por equipes que vai até o horário informado, com a solução
comentada disponível durante a prática.

Uso:  PYTHONPATH=/opt/CTFd python preparar_turma.py --fim 2026-10-15T14:30
      PYTHONPATH=/opt/CTFd python preparar_turma.py --apenas-cadastro

O horário de fim é em UTC.
"""

import argparse
import json
from datetime import datetime
from typing import Optional

from CTFd import create_app

CHAVE_DA_EXECUCAO = "minicurso-treino"
NOME_DA_EXECUCAO = "Minicurso Threat Hunting na Prática — treino"

# Os grupos são "Caso 1 · …" a "Caso 4 · …": em ordem numérica, e dentro de cada
# caso na ordem da história, que é a ordem em que o pacote cria os desafios.
ORDEM_DOS_CASOS = '(a, b) => a.localeCompare(b, "pt-BR", {numeric: true})'
ORDEM_DA_HISTORIA = "(a, b) => a.id - b.id"
# Dá para abrir cerca de sete dicas de nível médio antes do primeiro acerto.
PONTOS_INICIAIS = 300
TAMANHO_DA_EQUIPE = 5


def abrir_cadastro(set_config) -> None:
    """Cadastro aberto, equipes de até 5 e desafios só para quem entrou, como na prova."""
    set_config("registration_visibility", "public")
    set_config("challenge_visibility", "private")
    set_config("team_size", str(TAMANHO_DA_EQUIPE))


def dar_pontos_iniciais(set_config, db, Teams, Awards) -> int:
    """Liga o prêmio para as equipes novas e o concede às que já existem, pelo capitão."""
    from CTFd.plugins.hikari_plugin import hikari_pontos_iniciais as pontos

    set_config(pontos.CHAVE, str(PONTOS_INICIAIS))
    com_premio = {premio.team_id for premio in Awards.query.filter_by(name=pontos.NOME_DO_PREMIO)}
    sem_premio = [equipe for equipe in Teams.query.all() if equipe.id not in com_premio and equipe.captain_id]
    for equipe in sem_premio:
        db.session.add(Awards(user_id=equipe.captain_id, team_id=equipe.id, name=pontos.NOME_DO_PREMIO,
                              description=pontos.DESCRICAO, value=PONTOS_INICIAIS, category="Treino"))
    db.session.commit()
    return len(sem_premio)


def ordenar_por_caso(get_config, set_config) -> None:
    atual = get_config("theme_settings")
    definicoes = json.loads(atual) if atual else {}
    definicoes["challenge_category_order"] = ORDEM_DOS_CASOS
    definicoes["challenge_order"] = ORDEM_DA_HISTORIA
    set_config("theme_settings", json.dumps(definicoes, ensure_ascii=False))


def abrir_execucao(db, CompetitionRun, start_run, fim: datetime):
    agora = datetime.utcnow()
    minutos = int((fim - agora).total_seconds() // 60)
    execucao = CompetitionRun(key=CHAVE_DA_EXECUCAO, name=NOME_DA_EXECUCAO, scoring_mode="teams",
                              team_size_limit=TAMANHO_DA_EQUIPE,
                              duration_minutes=minutos, lesson_policy="during")
    db.session.add(execucao)
    db.session.commit()
    start_run(execucao, agora)
    return execucao


def main(fim: Optional[datetime]) -> None:
    app = create_app()
    with app.app_context():
        from CTFd.models import Awards, Teams, db
        from CTFd.utils import get_config, set_config
        from CTFd.plugins.hikari_plugin.hikari_competitions.models import CompetitionRun
        from CTFd.plugins.hikari_plugin.hikari_competitions.service import start_run

        abrir_cadastro(set_config)
        ordenar_por_caso(get_config, set_config)
        retroativos = dar_pontos_iniciais(set_config, db, Teams, Awards)
        print(f"CADASTRO aberto; equipes de até {TAMANHO_DA_EQUIPE}; desafios ordenados por caso; "
              f"{PONTOS_INICIAIS} pontos iniciais por equipe ({retroativos} equipe(s) já existente(s) receberam agora)")
        if fim is None:
            return
        execucao = abrir_execucao(db, CompetitionRun, start_run, fim)
        print(f"EXECUCAO {execucao.key} até {execucao.ends_at} UTC")


if __name__ == "__main__":
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("--fim", type=datetime.fromisoformat)
    analisador.add_argument("--apenas-cadastro", action="store_true",
                            help="só reabre o cadastro e a ordem numa instância já preparada")
    argumentos = analisador.parse_args()
    if not argumentos.apenas_cadastro and argumentos.fim is None:
        analisador.error("--fim é obrigatório para preparar a turma")
    main(None if argumentos.apenas_cadastro else argumentos.fim)
