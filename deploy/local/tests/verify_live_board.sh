#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Validates the Hikari live board beyond page availability:
# the page must render the projection surface and the JSON feed must expose
# current standings, recent solves, and timeline data from the CTFd database.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}

page=$(mktemp)
data=$(mktemp)
trap 'rm -f "$page" "$data"' EXIT

code=$(curl -sSL -o "$page" -w '%{http_code}' "$CTFD_URL/hikari/live")
[[ "$code" == "200" ]] || { echo "FAIL: /hikari/live returned $code"; exit 1; }
grep -q "Competição em tempo real" "$page" \
  || { echo "FAIL: live board missing header"; exit 1; }
grep -q "data-live-board" "$page" \
  || { echo "FAIL: live board missing JS mount point"; exit 1; }
grep -q "/plugins/hikari_plugin/assets/live.js" "$page" \
  || { echo "FAIL: live board missing polling script"; exit 1; }
grep -q "data-live-timeline-legend" "$page" \
  || { echo "FAIL: live board missing timeline legend mount point"; exit 1; }
grep -q "data-live-podio" "$page" \
  || { echo "FAIL: o placar perdeu o pódio vivo"; exit 1; }
grep -q "data-tela-cheia" "$page" && grep -q "/plugins/hikari_plugin/assets/tela-cheia.js" "$page" \
  || { echo "FAIL: o placar não oferece tela cheia"; exit 1; }
# Quem abre o placar precisa poder sair dele: o menu só some sob pedido.
estilo_do_placar=$(curl -sS "$CTFD_URL/plugins/hikari_plugin/assets/live.css")
if grep -qE "body:has\(main\.[a-z-]+\) > nav" <<<"$estilo_do_placar"; then
  echo "FAIL: o placar esconde o menu do site sem pedido"; exit 1
fi
for bloco in "Quem lidera" "A competição como um todo" "desafios já resolvidos por alguma equipe" "insignia-trofeu" "insignia-medalha"; do
  grep -q "$bloco" "$page" || { echo "FAIL: o placar não diz '$bloco'"; exit 1; }
done
# A soma de acertos cresce com o número de competidores e não diz nada à plateia.
if grep -q "acertos somados" "$page"; then
  echo "FAIL: o placar voltou a projetar a soma de acertos de todas as equipes"; exit 1
fi
echo "PASS: live board projection page rendered, with leader and overall blocks, medal podium and full screen"

script=$(curl -sS "$CTFD_URL/plugins/hikari_plugin/assets/live.js?v=20260513c")
grep -q "function legendRow" <<<"$script" \
  || { echo "FAIL: live board script missing timeline legend renderer"; exit 1; }
grep -q "function renderYAxis" <<<"$script" \
  || { echo "FAIL: live board script missing score axis renderer"; exit 1; }
if grep -q "teamName" <<<"$script"; then
  echo "FAIL: live board script contains stale teamName reference"
  exit 1
fi
echo "PASS: live board script includes legend renderer and axis labels"

style=$(curl -sS "$CTFD_URL/plugins/hikari_plugin/assets/live.css?v=20260513c")
grep -q "live-grid--lower" <<<"$style" \
  || { echo "FAIL: live board style missing lower grid rules"; exit 1; }
grep -q "height: clamp(22rem, 38vw, 30rem)" <<<"$style" \
  || { echo "FAIL: live timeline chart is not sized as the primary lower panel"; exit 1; }
echo "PASS: live board style gives the timeline enough space"

code=$(curl -sS -o "$data" -w '%{http_code}' "$CTFD_URL/hikari/live/data")
[[ "$code" == "200" ]] || { echo "FAIL: /hikari/live/data returned $code"; exit 1; }

jq -e '.generated_at and (.total_solves | type == "number")' "$data" >/dev/null \
  || { echo "FAIL: live data missing generated_at or total_solves"; exit 1; }
jq -e '(.waves.total | type == "number") and (.waves.released | type == "array")
       and (.pulse.investigating_now | type == "number") and (.pulse.siem_queries_last_hour | type == "number")' "$data" >/dev/null \
  || { echo "FAIL: o feed perdeu as fases da investigação ou o pulso"; exit 1; }
jq -e 'all(.team_standings[]; has("score_reached_at"))' "$data" >/dev/null \
  || { echo "FAIL: o feed não diz quando cada equipe chegou à pontuação"; exit 1; }
grep -q "/plugins/hikari_plugin/assets/momentos.js" "$page" && grep -q "data-live-momentos" "$page" \
  || { echo "FAIL: o placar perdeu os momentos da competição"; exit 1; }
grep -q "data-live-minha" "$page" && grep -q "classificacao" "$page" \
  || { echo "FAIL: o placar perdeu a posição de quem assiste ou o acesso à classificação completa"; exit 1; }
codigo=$(curl -sS -o /dev/null -w '%{http_code}' "$CTFD_URL/hikari/live/classificacao")
[[ "$codigo" == "200" ]] || { echo "FAIL: a classificação completa respondeu $codigo"; exit 1; }
completa=$(curl -sS "$CTFD_URL/hikari/live/classificacao/data")
[[ "$(jq '.teams | length' <<<"$completa")" -ge "$(jq '.team_standings | length' "$data")" ]] \
  || { echo "FAIL: a classificação completa traz menos equipes que o telão"; exit 1; }
[[ "$(curl -sS -o /dev/null -w '%{http_code}' "$CTFD_URL/hikari/live/minha-posicao")" == "302" ]] \
  || { echo "FAIL: a posição da equipe responde a quem não entrou na conta"; exit 1; }
echo "PASS: fases, pulso, momentos, posição de quem assiste e classificação completa"
jq -e '.team_standings | length > 0' "$data" >/dev/null \
  || { echo "FAIL: live data has no team standings"; exit 1; }
jq -e '.individual_standings | length > 0' "$data" >/dev/null \
  || { echo "FAIL: live data has no individual standings"; exit 1; }
jq -e '.recent_solves | length > 0' "$data" >/dev/null \
  || { echo "FAIL: live data has no recent solves"; exit 1; }
jq -e '.timeline | length > 0' "$data" >/dev/null \
  || { echo "FAIL: live data has no timeline points"; exit 1; }

# The clock follows the whole competition, and changes tone near the end.
# Without a running execution there is nothing to count, and a board that
# showed a countdown then would be lying.
jq -e '.podio.anuncio and (.podio.degraus | type == "array") and (.podio.destaques | type == "array")' "$data" >/dev/null \
  || { echo "FAIL: live data omits the podium"; exit 1; }
jq -e 'has("seconds_remaining")' "$data" >/dev/null \
  || { echo "FAIL: live data omits the remaining time"; exit 1; }
jq -e '.seconds_remaining == null' "$data" >/dev/null \
  || { echo "FAIL: a board with no running execution reported a countdown"; exit 1; }
echo "PASS: sem execução em andamento, o placar não anuncia contagem"

grep -q "data-live-countdown" "$page" \
  || { echo "FAIL: live board has no countdown element"; exit 1; }
grep -q "live-countdown\" *hidden" "$page" \
  || grep -q "data-live-countdown hidden" "$page" \
  || { echo "FAIL: the countdown is not hidden by default"; exit 1; }
for regra in RETA_FINAL_SECONDS ULTIMO_MINUTO_SECONDS live-countdown--reta-final live-solve--novo live-rank-row--subiu; do
  grep -q "$regra" <<<"$script" \
    || { echo "FAIL: live board script is missing $regra"; exit 1; }
done
grep -q "prefers-reduced-motion" <<<"$style" \
  || { echo "FAIL: the board animates without honouring reduced motion"; exit 1; }
echo "PASS: contagem regressiva e movimento presentes, com movimento reduzido respeitado"

top_team=$(jq -r '.team_standings[0].name' "$data")
top_score=$(jq -r '.team_standings[0].score' "$data")
# A cobertura foi lida pela plateia como andamento da prova. O que a projeção
# precisa dizer é onde está quem lidera, e como as faixas de pontos estão caindo.
dados_do_placar=$(mktemp)
trap 'rm -f "$dados_do_placar"' EXIT
curl -sS -o "$dados_do_placar" "$CTFD_URL/hikari/live/data"
python3 - "$dados_do_placar" <<'INTERNO'
import json, sys
d = json.load(open(sys.argv[1]))
faltando = [c for c in ("leader", "levels", "published_challenges", "solved_challenges") if c not in d]
if faltando:
    print(f"FAIL: o placar não publica {faltando}"); raise SystemExit(1)
lider = d["leader"]
primeiro = next((e for e in d["team_standings"] if e["score"] > 0), None)
if primeiro and (not lider or lider["name"] != primeiro["name"] or lider["score"] != primeiro["score"]):
    print("FAIL: o líder do placar não é o primeiro da classificação"); raise SystemExit(1)
if lider and lider["solved_challenges"] > d["published_challenges"]:
    print("FAIL: o líder aparece com mais desafios do que existem"); raise SystemExit(1)
for nivel in d["levels"] + (lider["levels"] if lider else []):
    if nivel["solved"] > nivel["total"]:
        print(f"FAIL: nível {nivel['level']} com {nivel['solved']} de {nivel['total']}"); raise SystemExit(1)
if sum(n["solved"] for n in d["levels"]) != d["solved_challenges"]:
    print("FAIL: os níveis não somam os desafios resolvidos"); raise SystemExit(1)
print(f"   líder {lider['name'] if lider else '-'}; resolvidos {d['solved_challenges']} de {d['published_challenges']}; "
      f"níveis: {[(n['level'], n['solved'], n['total']) for n in d['levels']]}")
INTERNO
echo "PASS: o líder é o primeiro da classificação, e os níveis fecham com os desafios resolvidos"

echo "PASS: live board data feed exposes standings, solves, and timeline"
echo "  top_team=$top_team score=$top_score"
