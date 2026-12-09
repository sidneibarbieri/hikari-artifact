#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# A solução comentada custa o desafio, e o preço tem de ser cobrado.
#
# A dica ajuda a chegar lá; a solução entrega o caminho inteiro. Só faz sentido
# se a prova em andamento não a oferecer, se o conteúdo ficar escondido até a
# troca, se a troca realmente encerrar a pontuação daquele desafio, e se quem já
# resolveu puder ler de graça. Esta conferência anda pelos quatro casos.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

stamp=$(date +%s)
jar=$(mktemp)
page=$(mktemp)
trap 'limpar' EXIT

limpar() {
  hikari_mariadb -e \
    "DELETE FROM hikari_lesson_unlocks WHERE challenge_id IN
       (SELECT id FROM challenges WHERE name LIKE 'licao%-$stamp');
     DELETE FROM hikari_challenge_lessons WHERE challenge_id IN
       (SELECT id FROM challenges WHERE name LIKE 'licao%-$stamp');
     DELETE FROM solves WHERE challenge_id IN
       (SELECT id FROM challenges WHERE name LIKE 'licao%-$stamp');
     DELETE FROM submissions WHERE challenge_id IN
       (SELECT id FROM challenges WHERE name LIKE 'licao%-$stamp');
     DELETE FROM flags WHERE challenge_id IN
       (SELECT id FROM challenges WHERE name LIKE 'licao%-$stamp');
     DELETE FROM hikari_challenges WHERE id IN
       (SELECT id FROM challenges WHERE name LIKE 'licao%-$stamp');
     UPDATE users SET team_id = NULL WHERE name = 'licao_$stamp';
     UPDATE teams SET captain_id = NULL WHERE name = 'eq_licao_$stamp';
     DELETE FROM teams WHERE name = 'eq_licao_$stamp';
     DELETE FROM users WHERE name = 'licao_$stamp';
     DELETE FROM challenges WHERE name LIKE 'licao%-$stamp';
     DELETE FROM hikari_competition_runs WHERE \`key\` = 'licao-$stamp';" > /dev/null 2>&1 || true
  rm -f "$jar" "$page"
}

nonce_de() { grep -oE 'name="nonce"[^>]*value="[^"]+"' "$1" | head -1 | sed -E 's/.*value="([^"]+)".*/\1/'; }
token_de() { grep -oE "'csrfNonce': *\"[^\"]+\"" "$1" | head -1 | sed -E 's/.*"([^"]+)"/\1/'; }
campo() { python3 -c "import json,sys; print(json.loads(sys.argv[1])$2)" "$1"; }

criar_desafio() {
  hikari_mariadb -e \
    "INSERT INTO challenges (name, description, max_attempts, value, category, type, state)
       VALUES ('$1', 'Descricao que basta para resolver.', 0, 100, 'Teste de licao', 'standard', 'visible');
     INSERT INTO flags (challenge_id, type, content, data)
       SELECT id, 'static', 'flag{$1}', 'case_insensitive' FROM challenges WHERE name = '$1';
     INSERT INTO hikari_challenge_lessons (challenge_id, answer, how_to_solve, worth_knowing, updated_at)
       SELECT id, 'A resposta e flag{$1}.', 'Filtre o conjunto e agrupe pelo campo.',
              'O campo .keyword casa o valor exato.', NOW() FROM challenges WHERE name = '$1';" > /dev/null
  hikari_mariadb -N -B -e "SELECT id FROM challenges WHERE name = '$1';" | tr -d '[:space:]'
}

echo "== 1. dois desafios, cada um com resposta comentada =="
antes=$(criar_desafio "licaoA-$stamp")
depois=$(criar_desafio "licaoB-$stamp")
[[ -n "$antes" && -n "$depois" ]] || { echo "FAIL: challenges were not created"; exit 1; }
echo "PASS: desafios $antes e $depois criados com lição"

echo
echo "== 2. o competidor entra e a competição está aberta =="
curl -sS -c "$jar" -b "$jar" -o "$page" "$CTFD_URL/register"
curl -sS -c "$jar" -b "$jar" -o /dev/null -X POST "$CTFD_URL/register" \
  --data-urlencode "hikari_termo_de_pesquisa=aceito" \
  --data-urlencode "name=licao_$stamp" --data-urlencode "email=licao_$stamp@teste.local" \
  --data-urlencode "password=LicaoTeste123" --data-urlencode "nonce=$(nonce_de "$page")"
curl -sS -c "$jar" -b "$jar" -o "$page" "$CTFD_URL/teams/new"
curl -sS -c "$jar" -b "$jar" -o /dev/null -X POST "$CTFD_URL/teams/new" \
  --data-urlencode "name=eq_licao_$stamp" --data-urlencode "nonce=$(nonce_de "$page")"
hikari_compose exec -T ctfd python - <<'PY' > /dev/null
from time import time
from CTFd import create_app
from CTFd.utils import set_config

app = create_app()
with app.app_context():
    agora = int(time())
    set_config("start", agora - 600)
    set_config("end", agora + 7200)
    set_config("paused", False)
PY
curl -sS -c "$jar" -b "$jar" -o "$page" "$CTFD_URL/challenges"
token=$(token_de "$page")
[[ -n "$token" ]] || { echo "FAIL: no CSRF token for the API"; exit 1; }
echo "PASS: competidor com equipe vê a tela de desafios"

echo
echo "== 3. com a prova em andamento, a solução não é oferecida =="
hikari_mariadb -e \
  "INSERT INTO hikari_competition_runs
     (\`key\`, name, scoring_mode, status, duration_minutes, starts_at, ends_at,
      lesson_policy, created_at, updated_at)
   VALUES ('licao-$stamp', 'Prova de licao', 'teams', 'running', 240,
           NOW() - INTERVAL 10 MINUTE, NOW() + INTERVAL 230 MINUTE,
           'after_end', NOW(), NOW());" > /dev/null
estado=$(curl -sS -c "$jar" -b "$jar" "$CTFD_URL/hikari/challenges/$antes/licao")
[[ "$(campo "$estado" "['exists']")" == "True" ]] || { echo "FAIL: lesson not visible"; exit 1; }
[[ "$(campo "$estado" "['available']")" == "False" ]] \
  || { echo "FAIL: a solução foi oferecida com a prova em andamento"; exit 1; }
recusa=$(curl -sS -c "$jar" -b "$jar" -o /dev/null -w '%{http_code}' \
  -X POST "$CTFD_URL/hikari/challenges/$antes/aprender" \
  -H "Content-Type: application/json" -H "CSRF-Token: $token")
[[ "$recusa" == "403" ]] \
  || { echo "FAIL: abrir a solução durante a prova devolveu $recusa, esperado 403"; exit 1; }
echo "PASS: durante a prova a solução fica fechada"

echo
echo "== 4. encerrada a prova, a solução abre mas o conteúdo espera a troca =="
hikari_mariadb -e \
  "UPDATE hikari_competition_runs SET status = 'finished', ends_at = NOW() - INTERVAL 1 MINUTE
     WHERE \`key\` = 'licao-$stamp';" > /dev/null
estado=$(curl -sS -c "$jar" -b "$jar" "$CTFD_URL/hikari/challenges/$antes/licao")
[[ "$(campo "$estado" "['exists']")" == "True" ]] || { echo "FAIL: lesson not visible"; exit 1; }
[[ "$(campo "$estado" "['opened']")" == "False" ]] || { echo "FAIL: lesson already opened"; exit 1; }
estado=$(curl -sS -c "$jar" -b "$jar" "$CTFD_URL/hikari/challenges/$antes/licao")
[[ "$(campo "$estado" "['available']")" == "True" ]] \
  || { echo "FAIL: a solução não abriu depois do encerramento"; exit 1; }
[[ "$(campo "$estado" "['opened']")" == "False" ]] || { echo "FAIL: lesson already opened"; exit 1; }
[[ "$(campo "$estado" "['content']")" == "None" ]] \
  || { echo "FAIL: o conteúdo veio sem a troca"; exit 1; }
echo "PASS: oferecida depois do fim, com o conteúdo ainda escondido"

echo
echo "== 5. abrir a solução entrega as três partes =="
aberta=$(curl -sS -c "$jar" -b "$jar" -X POST "$CTFD_URL/hikari/challenges/$antes/aprender" \
  -H "Content-Type: application/json" -H "CSRF-Token: $token")
[[ "$(campo "$aberta" "['opened']")" == "True" ]] || { echo "FAIL: lesson did not open"; exit 1; }
for parte in answer how_to_solve worth_knowing; do
  texto=$(campo "$aberta" "['content']['$parte']")
  [[ -n "$texto" && "$texto" != "None" ]] \
    || { echo "FAIL: a lição veio sem a parte '$parte'"; exit 1; }
done
echo "PASS: gabarito, caminho e detalhe entregues"

echo
echo "== 6. depois da troca, a flag certa não pontua mais =="
recusa=$(curl -sS -c "$jar" -b "$jar" -X POST "$CTFD_URL/api/v1/challenges/attempt" \
  -H "Content-Type: application/json" -H "CSRF-Token: $token" \
  -d "{\"challenge_id\": $antes, \"submission\": \"flag{licaoA-$stamp}\"}")
[[ "$(campo "$recusa" "['data']['status']")" == "incorrect" ]] \
  || { echo "FAIL: a forfeited challenge still scored: $recusa"; exit 1; }
resolvidos=$(hikari_mariadb -N -B -e \
  "SELECT COUNT(*) FROM solves WHERE challenge_id = $antes;" | tr -d '[:space:]')
[[ "$resolvidos" == "0" ]] \
  || { echo "FAIL: the forfeited challenge recorded $resolvidos solve(s)"; exit 1; }
echo "PASS: submissão recusada e nenhum acerto registrado"

echo
echo "== 7. quem já resolveu lê de graça =="
acerto=$(curl -sS -c "$jar" -b "$jar" -X POST "$CTFD_URL/api/v1/challenges/attempt" \
  -H "Content-Type: application/json" -H "CSRF-Token: $token" \
  -d "{\"challenge_id\": $depois, \"submission\": \"flag{licaoB-$stamp}\"}")
[[ "$(campo "$acerto" "['data']['status']")" == "correct" ]] \
  || { echo "FAIL: the second challenge did not solve: $acerto"; exit 1; }
depois_aberta=$(curl -sS -c "$jar" -b "$jar" -X POST "$CTFD_URL/hikari/challenges/$depois/aprender" \
  -H "Content-Type: application/json" -H "CSRF-Token: $token")
[[ "$(campo "$depois_aberta" "['already_solved']")" == "True" ]] \
  || { echo "FAIL: the lesson did not recognise the solve"; exit 1; }
mantidos=$(hikari_mariadb -N -B -e \
  "SELECT COUNT(*) FROM solves WHERE challenge_id = $depois;" | tr -d '[:space:]')
[[ "$mantidos" == "1" ]] || { echo "FAIL: the solve was lost when the lesson opened"; exit 1; }
echo "PASS: lição aberta sem custo e o acerto continua de pé"

# A API liberava a lição e a tela nunca a mostrava: os módulos do tema iniciam o
# Alpine antes de licao.js rodar, e um registro só em alpine:init chegava tarde,
# deixando o componente indefinido no modal. Sem navegador na suíte, confere-se o
# contrato do script servido: ele registra também quando o Alpine já existe.
servido=$(curl -sS "$CTFD_URL/plugins/hikari_plugin/assets/licao.js")
grep -q 'if (window.Alpine)' <<<"$servido" \
  || { echo "FAIL: licao.js só registra a lição em alpine:init, que já passou quando ele roda"; exit 1; }
grep -q 'window.Alpine.data("Lesson"' <<<"$servido" \
  || { echo "FAIL: licao.js não registra o componente Lesson"; exit 1; }
echo "PASS: o componente da lição é registrado mesmo com o Alpine já iniciado"

echo
echo "PASS: a solução comentada fica fechada durante a prova, esconde o conteúdo"
echo "      até a troca, cobra o desafio de quem ainda não resolveu, e é"
echo "      gratuita para quem já resolveu"
