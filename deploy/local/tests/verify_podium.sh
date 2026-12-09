#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# A tela de premiação é fotografada. Um erro nela vira a foto do evento, então
# o que ela anuncia é conferido aqui antes de chegar ao projetor: resultado só
# depois do encerramento, pódio só com quem pontuou, e empate dito como empate.

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

CTFD_URL=${CTFD_URL:-http://localhost:8000}

hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python - <<'PY' | grep -E '^(PASS|FAIL)'
from CTFd import create_app

# Os módulos do CTFd consultam a aplicação corrente já ao serem importados.
contexto = create_app().app_context()
contexto.push()

from CTFd.plugins.hikari_plugin.hikari_live.dto import LearningPulse, LiveBoard, LiveStanding, WaveProgress
from CTFd.plugins.hikari_plugin.hikari_live.podium import montar_podio


def equipe(posicao, nome, pontos):
    return LiveStanding(position=posicao, account_id=posicao, name=nome, score=pontos,
                        solves=pontos // 100, score_reached_at=None)


def placar(*equipes):
    return LiveBoard(generated_at="2026-10-15T15:00:00Z", total_solves=0,
                     solved_challenges=0, published_challenges=165,
                     levels=[], active_teams=len(equipes), active_users=0,
                     team_standings=list(equipes), individual_standings=[],
                     recent_solves=[], timeline=[],
                     waves=WaveProgress(total=0, released=[]),
                     pulse=LearningPulse(investigating_now=0, siem_queries_last_hour=0))


def exigir(condicao, mensagem):
    if not condicao:
        print(f"FAIL: {mensagem}", flush=True)
        raise SystemExit(1)
    print(f"PASS: {mensagem}", flush=True)


disputa = placar(equipe(1, "Alfa", 900), equipe(2, "Beta", 700),
                 equipe(3, "Gama", 300), equipe(4, "Delta", 0))

final = montar_podio(disputa, "finished")
exigir(final.anuncio.rotulo == "Resultado final", "encerrada, a tela anuncia resultado final")
exigir([d.name for d in final.degraus] == ["Alfa", "Beta", "Gama"], "sobem ao pódio as três primeiras")
exigir(final.desfecho == "Alfa venceu com 200 pontos de vantagem sobre Beta.",
       "a vantagem do campeão é dita em pontos")

parcial = montar_podio(disputa, "running")
exigir(parcial.anuncio.rotulo == "Classificação parcial", "em andamento, não se anuncia resultado")
exigir(parcial.desfecho.startswith("Alfa lidera"), "em andamento, quem está na frente lidera, não venceu")

antes = montar_podio(disputa, "scheduled")
exigir(antes.degraus == [] and antes.desfecho is None, "antes do início ninguém sobe ao pódio")
exigir(not montar_podio(disputa, None).anuncio.mostra_classificacao, "sem execução, nada é classificado")

empate = montar_podio(placar(equipe(1, "Alfa", 500), equipe(2, "Beta", 500)), "finished")
exigir("empataram em 500 pontos" in empate.desfecho and "chegado primeiro" in empate.desfecho,
       "empate em pontos é dito como empate, com o critério de desempate")
exigir("0 pontos de vantagem" not in empate.desfecho, "o empate não vira vitória por zero pontos")

sem_pontos = montar_podio(placar(equipe(1, "Alfa", 400), equipe(2, "Beta", 0)), "finished")
exigir([d.name for d in sem_pontos.degraus] == ["Alfa"], "quem não pontuou não sobe ao pódio")
exigir(sem_pontos.desfecho is None, "com uma equipe só no pódio não há vantagem a anunciar")

from CTFd.plugins.hikari_plugin.hikari_live.destaques import EntradasDosDestaques
from CTFd.plugins.hikari_plugin.hikari_live.dto import CompetitorCount, TeamPrecision


def pessoa(posicao, nome, pontos):
    return LiveStanding(position=posicao, account_id=100 + posicao, name=nome, score=pontos,
                        solves=pontos // 100, score_reached_at=None)


def contagem(nome, quantos, equipe_nome="Alfa"):
    return CompetitorCount(account_id=hash(nome) % 1000, name=nome, team_name=equipe_nome,
                           count=quantos)


def destaques_de(**entradas):
    return {d.chave: d for d in montar_podio(disputa, "finished", EntradasDosDestaques(**entradas)).destaques}


pessoas = [pessoa(1, "Ana", 600), pessoa(2, "Davi", 600), pessoa(3, "Caio", 0)]
completos = destaques_de(
    competidores=pessoas, equipe_de={101: "Alfa", 102: "Beta"},
    primeiros_acertos=[contagem("Davi", 4, "Beta"), contagem("Ana", 2)],
    precisao_das_equipes=[TeamPrecision(name="Alfa", solved=10, first_try=8),
                          TeamPrecision(name="Beta", solved=8, first_try=3),
                          TeamPrecision(name="Delta", solved=2, first_try=2)],
    fases_abertas=[CompetitorCount(account_id=1, name="Beta", count=3), CompetitorCount(account_id=2, name="Alfa", count=1)])
exigir(list(completos) == ["artilharia", "primeiro", "mira", "fase"],
       "a tela premia maior pontuação, pioneirismo, precisão e abertura de fases")
exigir(all(d.chave != "persistencia" for d in completos.values()), "nenhum destaque premia tentativa e erro")
exigir(all(d.criterio for d in completos.values()), "todo destaque diz na tela o critério que o define")
exigir(completos["artilharia"].nome == "Ana" and completos["artilharia"].equipe == "Alfa"
       and "Davi" in completos["artilharia"].nota,
       "empate individual em pontos é dito, com o critério de desempate")
exigir(completos["primeiro"].nome == "Davi" and completos["primeiro"].valor == "4 desafios resolvidos primeiro",
       "quem mais resolveu primeiro é nomeado com a contagem")
exigir(completos["mira"].nome == "Alfa" and completos["mira"].valor == "80% na primeira resposta (8 de 10 desafios)",
       "a precisão é a equipe com maior proporção de desafios resolvidos na primeira resposta")
exigir(completos["fase"].nome == "Beta" and completos["fase"].valor == "3 fases abertas para todos",
       "quem mais abriu fases da investigação é nomeado com a contagem")

poucos = destaques_de(precisao_das_equipes=[TeamPrecision(name="Delta", solved=2, first_try=2)])
exigir("mira" not in poucos, "equipe com poucos desafios não ganha a precisão por acaso")

dividido = destaques_de(primeiros_acertos=[contagem("Ana", 3), contagem("Davi", 3)])
exigir(dividido["primeiro"].nome == "Ana e Davi" and "dividida" in dividido["primeiro"].nota,
       "primeiros acertos empatados dividem a marca, sem desempate inventado")

ninguem = montar_podio(placar(equipe(1, "Alfa", 0)), "finished").destaques
exigir(ninguem == [], "sem pontos, primeiros acertos nem fases abertas, não há destaque a anunciar")
exigir(montar_podio(disputa, "scheduled", EntradasDosDestaques(competidores=pessoas)).destaques == [],
       "antes do início não há destaque")
PY

pagina=$(mktemp)
trap 'rm -f "$pagina"' EXIT
codigo=$(curl -sS -o "$pagina" -w '%{http_code}' "$CTFD_URL/hikari/live/podio")
[[ "$codigo" == "200" ]] || { echo "FAIL: /hikari/live/podio respondeu $codigo"; exit 1; }
# "0 pontos de vantagem" também é o fim de "100 pontos de vantagem"; o zero
# precisa estar sozinho.
if grep -qE "(^|[^0-9])0 pontos de vantagem" "$pagina"; then
  echo "FAIL: a tela publicada anuncia vitória por zero pontos"
  exit 1
fi
# Antes do encerramento a cerimônia não antecipa resultado; depois, anuncia.
grep -qE "Resultado final|revelado no encerramento" "$pagina" \
  || { echo "FAIL: a tela publicada não diz em que estado a competição está"; exit 1; }
echo "PASS: a tela publicada diz em que estado a competição está"
