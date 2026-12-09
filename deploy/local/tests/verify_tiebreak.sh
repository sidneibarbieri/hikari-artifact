#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Duas equipes empatadas em pontos não podem ter um campeão no telão e outro no
# placar oficial. A regra é uma só: pontos; depois, quem chegou antes a essa
# pontuação, contando a dica aberta, que também muda a pontuação; depois, a
# ordem de registro. O cenário abaixo é o que separava as duas telas: a equipe
# que acertou antes, mas abriu uma dica depois, chegou depois ao empate.

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python - <<'PY' | grep -E '^(PASS|FAIL)'
from datetime import datetime, timedelta

from CTFd import create_app

create_app().app_context().push()

from CTFd.cache import clear_standings
from CTFd.models import Awards, Challenges, Solves, Teams, Users, db
from CTFd.utils.scores import get_team_standings
from CTFd.plugins.hikari_plugin.hikari_live.podium import montar_podio
from CTFd.plugins.hikari_plugin.hikari_live.queries import build_live_board


def exigir(condicao, mensagem):
    print(f"{'PASS' if condicao else 'FAIL'}: {mensagem}", flush=True)
    if not condicao:
        raise SystemExit(1)


marca = datetime.utcnow().strftime("%H%M%S%f")
# No futuro próximo: nenhuma equipe de verdade chega a essa pontuação neste instante.
largada = datetime.utcnow() + timedelta(days=3650)
maior = Challenges.query.filter(Challenges.value > 0).order_by(Challenges.value.desc()).first()
medio = Challenges.query.filter(Challenges.value > 0, Challenges.value < maior.value).order_by(
    Challenges.value.desc()).first()
criados = []


def equipe(nome):
    registro = Teams(name=f"{nome} {marca}", email=f"{nome.lower()}{marca}@desempate.local")
    db.session.add(registro)
    db.session.flush()
    pessoa = Users(name=f"{nome.lower()}_{marca}", email=f"p{nome.lower()}{marca}@desempate.local",
                   password="nao-usada", team_id=registro.id, verified=True)
    db.session.add(pessoa)
    db.session.flush()
    criados.extend([pessoa, registro])
    return registro, pessoa


def acerto(time_, pessoa, desafio, minutos):
    solve = Solves(challenge_id=desafio.id, user_id=pessoa.id, team_id=time_.id, ip="127.0.0.1",
                   provided="desempate", date=largada + timedelta(minutes=minutos))
    db.session.add(solve)
    criados.append(solve)


def dica(time_, pessoa, custo, minutos):
    premio = Awards(user_id=pessoa.id, team_id=time_.id, name="Dica", value=-custo,
                    date=largada + timedelta(minutes=minutos))
    db.session.add(premio)
    criados.append(premio)


try:
    diferenca = maior.value - medio.value
    exigir(diferenca > 0, "há desafios de valores diferentes para montar o empate")
    # Muito acima de qualquer pontuação real, para as duas ocuparem o topo.
    reforco = Challenges.query.filter(Challenges.value > 0, Challenges.id.notin_([maior.id, medio.id])).order_by(
        Challenges.id).limit(60).all()

    rapida, pessoa_rapida = equipe("Rapida")
    com_dica, pessoa_com_dica = equipe("ComDica")
    for indice, desafio in enumerate(reforco):
        acerto(rapida, pessoa_rapida, desafio, indice)
        acerto(com_dica, pessoa_com_dica, desafio, indice)
    # Rápida: fecha a pontuação no minuto 50.
    acerto(rapida, pessoa_rapida, medio, 50)
    # Com dica: acerta o desafio maior antes, no minuto 45, e abre uma dica no 60
    # que a leva exatamente à mesma pontuação.
    acerto(com_dica, pessoa_com_dica, maior, 45)
    dica(com_dica, pessoa_com_dica, diferenca, 60)
    db.session.commit()
    clear_standings()

    oficial = [linha.team_id for linha in get_team_standings()]
    exigir(oficial.index(rapida.id) < oficial.index(com_dica.id),
           "no placar oficial, quem chegou antes à pontuação fica à frente")

    placar = build_live_board()
    ao_vivo = [linha.account_id for linha in placar.team_standings]
    exigir(ao_vivo[:2] == [rapida.id, com_dica.id], "o ao vivo mostra a mesma ordem do placar oficial")
    exigir(placar.team_standings[0].score == placar.team_standings[1].score, "as duas estão empatadas em pontos")
    exigir(placar.team_standings[1].score_reached_at > placar.team_standings[0].score_reached_at,
           "a dica aberta conta como o momento em que a equipe chegou à pontuação")

    podio = montar_podio(placar, "finished")
    exigir(podio.degraus[0].account_id == rapida.id, "o pódio coroa a mesma equipe do placar oficial")
    exigir("chegado primeiro" in podio.desfecho, "o pódio diz o critério do desempate")
finally:
    # Acertos e dicas antes das contas que os fizeram.
    db.session.rollback()
    for registro in reversed(criados):
        db.session.delete(db.session.merge(registro))
    db.session.commit()
    clear_standings()
PY
