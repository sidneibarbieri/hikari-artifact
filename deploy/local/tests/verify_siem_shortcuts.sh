#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Proves every shortcut on the SIEM page finds something.
#
# A shortcut that returns nothing reads as a broken platform to the competitor
# who clicks it in the first minute. Four of the six once queried fields that
# this deployment never had — response, request, user_agent — and a fifth
# opened a fifteen-minute window over logs that are months old.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

# Atalhos e período saem do mesmo módulo que monta a página. O plugin só
# importa dentro da aplicação, e a inicialização dela também escreve na saída:
# a linha que interessa vem marcada.
listar_atalhos='
for atalho in summary.atalhos_de_caca():
    print("ATALHO", atalho.kql)
'
exemplo_de_estado='
print("ATALHO", summary.estado_do_discover("event.dataset:dns"))
'
no_ctfd() {
  local programa="from CTFd import create_app
with create_app().app_context():
    from CTFd.plugins.hikari_plugin.hikari_kibana_gateway import summary
$(sed 's/^/    /' <<<"$1")"
  hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python -c "$programa" 2>/dev/null \
    | sed -n 's/^ATALHO //p'
}

# mapfile arrived in bash 4 and this runs on hosts that still ship bash 3.
consultas=()
while IFS= read -r linha; do
  consultas+=("$linha")
done < <(no_ctfd "$listar_atalhos")
[[ "${#consultas[@]}" -gt 0 ]] || { echo "FAIL: the SIEM page offers no shortcuts"; exit 1; }

estado=$(no_ctfd "$exemplo_de_estado")
if ! grep -qE "from:now-[0-9]+y" <<<"$estado"; then
  echo "FAIL: os atalhos abrem um período mais curto que a idade dos registros: $estado"
  exit 1
fi
echo "PASS: ${#consultas[@]} atalhos, todos com período que cobre os registros"

# O Discover do Kibana 8 lê o estado depois de "#/". Na query string, busca e
# período eram descartados em silêncio: o atalho abria o índice inteiro, sem filtro.
[[ "$estado" == "#/?_g="* ]] \
  || { echo "FAIL: o atalho não passa busca e período no fragmento que o Discover lê: $estado"; exit 1; }
echo "PASS: todos os atalhos passam busca e período no fragmento que o Discover lê"

vazios=0
for consulta in "${consultas[@]}"; do
  total=$(python3 -c "import json,sys; print(json.dumps({'query':{'query_string':{'query':sys.argv[1]}}}))" "$consulta" \
    | hikari_compose exec -T elasticsearch curl -sS -H 'Content-Type: application/json' \
        "http://localhost:9200/competition1/_count" --data-binary @- \
    | python3 -c "import json,sys; print(json.load(sys.stdin).get('count', 0))")
  if [[ "$total" == "0" ]]; then
    echo "  vazio: $consulta"
    vazios=$((vazios + 1))
  fi
done
[[ "$vazios" == "0" ]] || { echo "FAIL: $vazios atalho(s) não encontram nenhum evento"; exit 1; }
echo "PASS: todo atalho encontra eventos no índice"

echo
echo "Atalhos do SIEM verificados."
