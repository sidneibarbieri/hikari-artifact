#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Verifies that the scientific analysis describes competitors and nobody else.
#
# Whoever runs the competition browses the admin panel throughout the event,
# and those actions land in the same activity log that describes competitors.
# Counting them inflates every aggregation and turns an admin with no team into
# an "active team" — which is exactly what the dashboard showed on the eve.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_EMAIL=${ADMIN_EMAIL:-admin@hikari.local}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

pote=$(mktemp); pagina=$(mktemp)
trap 'rm -f "$pote" "$pagina"' EXIT

nonce() { grep -oE 'name="nonce"[^>]*value="[^"]+"' "$pagina" | head -1 | sed -E 's/.*value="([^"]+)".*/\1/'; }

consulta() {
  hikari_mariadb -N -e "$1" | tr -d '\r\n'
}

curl -sS -c "$pote" -b "$pote" -o "$pagina" "$CTFD_URL/login"
curl -sS -c "$pote" -b "$pote" -o /dev/null -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_EMAIL" --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$(nonce)"

# Navegar no painel é trabalho da organização e gera registro de atividade.
for _ in 1 2 3; do
  curl -sS -c "$pote" -b "$pote" -o /dev/null "$CTFD_URL/admin/challenges"
done

execucao=$(consulta "SELECT \`key\` FROM hikari_competition_runs WHERE status IN ('scheduled','running','paused') ORDER BY id DESC LIMIT 1;")
[[ -n "$execucao" ]] || execucao=$(consulta "SELECT competition_key FROM hikari_activity ORDER BY id DESC LIMIT 1;")

de_admin=$(consulta "SELECT COUNT(*) FROM hikari_activity a JOIN users u ON u.id = a.actor_id
                     WHERE u.type = 'admin' AND a.competition_key = '$execucao';")
echo "  registros de administrador nesta execução: $de_admin"

curl -sS -c "$pote" -b "$pote" -o "$pagina" "$CTFD_URL/admin/hikari/research"
grep -q "An\|Análise" "$pagina" || { echo "FAIL: a tela de análise não carregou"; exit 1; }

# O total mostrado tem de ignorar o que o administrador fez.
mostrado=$(python3 - "$pagina" <<'PY'
import re, sys, html
texto = open(sys.argv[1], encoding="utf-8").read()
bloco = re.search(r'TOTAL DE EVENTOS.*?kpi-value">\s*([0-9]+)', texto, re.S | re.I)
print(bloco.group(1) if bloco else "?")
PY
)
de_competidor=$(consulta "SELECT COUNT(*) FROM hikari_activity a JOIN users u ON u.id = a.actor_id
                          WHERE u.type = 'user' AND a.competition_key = '$execucao';")
echo "  eventos de competidor no banco: $de_competidor | total exibido: $mostrado"

[[ "$mostrado" == "$de_competidor" ]] \
  || { echo "FAIL: a tela mostra $mostrado eventos, mas só $de_competidor são de competidor"; exit 1; }
echo "PASS: o total de eventos conta apenas competidores"

equipes=$(python3 - "$pagina" <<'PY'
import re, sys
texto = open(sys.argv[1], encoding="utf-8").read()
bloco = re.search(r'EQUIPES ATIVAS.*?kpi-value">\s*([0-9]+)', texto, re.S | re.I)
print(bloco.group(1) if bloco else "?")
PY
)
reais=$(consulta "SELECT COUNT(DISTINCT a.team_id) FROM hikari_activity a JOIN users u ON u.id = a.actor_id
                  WHERE u.type = 'user' AND a.team_id IS NOT NULL AND a.competition_key = '$execucao';")
echo "  equipes com evento no banco: $reais | equipes ativas exibidas: $equipes"
[[ "$equipes" == "$reais" ]] \
  || { echo "FAIL: a tela conta $equipes equipes ativas, mas só $reais têm evento"; exit 1; }
echo "PASS: equipes ativas conta apenas equipes de verdade"

# Toda medição desta superfície nasce da mesma raiz. Uma função nova que
# consulte o log direto reabre o buraco sem que a tela mostre nada de errado.
fora=$(CONSULTAS="$LOCAL_DIR/../../ctfd/CTFd/plugins/hikari_plugin/hikari_research/queries.py" python3 - <<'INTERNO'
import os
import re
from pathlib import Path
codigo = Path(os.environ["CONSULTAS"]).read_text()
# available_competition_keys apenas lista as execuções do seletor: não mede nada.
permitidas = {"available_competition_keys"}
fora = []
for bloco in re.split(r"\ndef ", codigo)[1:]:
    nome = bloco.split("(")[0]
    if nome in permitidas or "HikariActivity" not in bloco:
        continue
    if "_filtered_activity_query" not in bloco and "_somente_competidores" not in bloco:
        fora.append(nome)
print(",".join(fora))
INTERNO
)
[[ -z "$fora" ]] || { echo "FAIL: medições consultam o log fora da raiz: $fora"; exit 1; }
echo "PASS: toda medição da análise passa pelo filtro de competidores"
