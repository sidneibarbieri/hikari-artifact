# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Pontos iniciais para abrir dicas pagas no treino.

No treino, a dica paga ensina tanto quanto o desafio, mas quem acabou de chegar
tem zero pontos e não consegue abri-la. Quando a configuração
`hikari_pontos_iniciais` vale mais que zero, cada conta nova de competidor
(modo individual) ou cada equipe nova (modo por equipes, em que a equipe paga a
dica) recebe esse saldo como prêmio; na equipe, ele fica com o capitão. Sem a
configuração, como na prova, nada muda.
"""

from datetime import datetime

from sqlalchemy import event, select

from CTFd.models import Awards, Configs, Teams, Users

CHAVE = "hikari_pontos_iniciais"
NOME_DO_PREMIO = "Pontos iniciais"
# i18n: fora da tela — gravado no banco ao criar a conta
DESCRICAO = "Saldo do treino para abrir dicas pagas."


def configuracao(conexao, chave: str) -> str:
    return conexao.execute(select(Configs.value).where(Configs.key == chave)).scalar() or ""


def pontos_configurados(conexao) -> int:
    valor = configuracao(conexao, CHAVE)
    return int(valor) if valor else 0


def premiar(conexao, user_id, team_id) -> None:
    pontos = pontos_configurados(conexao)
    if pontos <= 0:
        return
    conexao.execute(Awards.__table__.insert().values(
        user_id=user_id, team_id=team_id, type="standard", name=NOME_DO_PREMIO,
        description=DESCRICAO, value=pontos, category="Treino", date=datetime.utcnow()))


def ao_criar_conta(mapper, conexao, usuario) -> None:
    if usuario.type == "user" and configuracao(conexao, "user_mode") != "teams":
        premiar(conexao, usuario.id, None)


def ao_criar_equipe(mapper, conexao, equipe) -> None:
    """O saldo da equipe é a soma dos integrantes: o prêmio fica com o capitão, marcado com a equipe."""
    if configuracao(conexao, "user_mode") == "teams" and equipe.captain_id:
        premiar(conexao, equipe.captain_id, equipe.id)


def register() -> None:
    for modelo, ouvinte in ((Users, ao_criar_conta), (Teams, ao_criar_equipe)):
        if not event.contains(modelo, "after_insert", ouvinte):
            event.listen(modelo, "after_insert", ouvinte)
