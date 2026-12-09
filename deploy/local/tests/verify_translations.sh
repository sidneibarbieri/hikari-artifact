#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# A plataforma fala português e inglês. O catálogo dentro da imagem tem de
# estar completo e compilado, e a mesma tela tem de sair no idioma de quem lê:
# o padrão da instalação para o visitante, a preferência da conta para quem
# entrou.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
FERRAMENTA=$(cd "$LOCAL_DIR/../i18n" && pwd)
source "$LOCAL_DIR/lib/compose.sh"

carimbo=$(date +%s)
cookies=$(mktemp)
pagina=$(mktemp)
trap 'rm -f "$cookies" "$pagina"' EXIT

falhar() { echo "FAIL: $1"; exit 1; }

valor_na_pagina() {
  grep -oE "$1" "$pagina" | head -1 | sed -E 's/.*"([^"]+)"$/\1/'
}

abrir() {
  curl -sS -c "$cookies" -b "$cookies" -o "$pagina" -w '%{http_code}' "$CTFD_URL$1"
}

exigir() {
  local texto=$1 contexto=$2
  grep -qF -- "$texto" "$pagina" || falhar "$contexto: faltou \"$texto\""
}

recusar() {
  local texto=$1 contexto=$2
  if grep -qF -- "$texto" "$pagina"; then
    falhar "$contexto: apareceu \"$texto\""
  fi
}

conferir_catalogo_da_imagem() {
  hikari_compose exec -T ctfd mkdir -p /tmp/hikari-i18n
  hikari_compose cp "$FERRAMENTA/traducoes.py" ctfd:/tmp/hikari-i18n/traducoes.py
  hikari_compose cp "$FERRAMENTA/pendentes.txt" ctfd:/tmp/hikari-i18n/pendentes.txt
  hikari_compose exec -T ctfd python /tmp/hikari-i18n/traducoes.py conferir --raiz /opt/CTFd
}

cadastrar_competidor() {
  abrir /register >/dev/null
  local nonce
  nonce=$(valor_na_pagina 'name="nonce"[^>]*value="[^"]+"')
  [[ -n "$nonce" ]] || falhar "o cadastro não ofereceu nonce"
  curl -sS -c "$cookies" -b "$cookies" -o /dev/null -X POST "$CTFD_URL/register" \
    --data-urlencode "hikari_termo_de_pesquisa=aceito" \
    --data-urlencode "name=idioma_${carimbo}" \
    --data-urlencode "email=idioma_${carimbo}@hikari.local" \
    --data-urlencode "password=idioma-${carimbo}" \
    --data-urlencode "nonce=$nonce"
}

escolher_idioma_da_conta() {
  local nonce
  nonce=$(nonce_da_sessao /settings)
  [[ -n "$nonce" ]] || falhar "a conta não recebeu nonce de sessão"
  local codigo
  codigo=$(curl -sS -c "$cookies" -b "$cookies" -o /dev/null -w '%{http_code}' \
    -X PATCH "$CTFD_URL/api/v1/users/me" -H "CSRF-Token: $nonce" \
    -H 'Content-Type: application/json' --data "{\"language\": \"$1\"}")
  [[ "$codigo" == "200" ]] || falhar "a conta não aceitou o idioma $1 (HTTP $codigo)"
}

nonce_da_sessao() {
  abrir "$1" >/dev/null
  valor_na_pagina "'csrfNonce': \"[^\"]+\""
}

trocar_pelo_seletor() {
  local nonce
  nonce=$(nonce_da_sessao /)
  curl -sS -c "$cookies" -b "$cookies" -o /dev/null -w '%{http_code}' \
    -X POST "$CTFD_URL/idioma/$1" -H "Referer: $CTFD_URL/" --data-urlencode "nonce=$nonce"
}

conferir_catalogo_da_imagem

[[ "$(abrir /)" == "200" ]] || falhar "a página inicial não abriu para o visitante"
exigir "Ao vivo" "visitante, padrão da instalação"
exigir "Como participar" "visitante, padrão da instalação"
recusar ">Live<" "visitante, padrão da instalação"
exigir '<html lang="pt-BR">' "visitante, padrão da instalação"
exigir "Threat hunting gamificado, individual ou em equipe." "página inicial em português"
exigir "construído sobre o" "rodapé em português"
echo "PASS: o visitante lê o padrão da instalação, em português"

[[ "$(trocar_pelo_seletor en)" == "302" ]] || falhar "o seletor não trocou o idioma do visitante"
abrir / >/dev/null
exigir '<html lang="en">' "visitante que escolheu inglês"
exigir "How to take part" "visitante que escolheu inglês"
exigir "Português" "visitante que escolheu inglês"
exigir "Gamified threat hunting, individually or in teams." "página inicial em inglês"
exigir "Live scoreboard" "página inicial em inglês"
exigir "built on" "rodapé em inglês"
recusar "gamificado" "página inicial em inglês"
[[ "$(trocar_pelo_seletor pt_BR)" == "302" ]] || falhar "o seletor não devolveu o português"
abrir / >/dev/null
exigir "Como participar" "visitante de volta ao português"
echo "PASS: o seletor troca o idioma do visitante e volta"

codigo=$(curl -sS -c "$cookies" -b "$cookies" -o /dev/null -w '%{http_code}' -X POST "$CTFD_URL/idioma/en")
[[ "$codigo" == "403" ]] || falhar "troca de idioma sem nonce respondeu $codigo"
[[ "$(trocar_pelo_seletor xx)" == "404" ]] || falhar "idioma desconhecido foi aceito"
echo "PASS: troca sem nonce é recusada e idioma desconhecido não existe"

cadastrar_competidor
escolher_idioma_da_conta en
[[ "$(abrir /)" == "200" ]] || falhar "a página inicial não abriu em inglês"
exigir "How to take part" "conta em inglês"
exigir "Log out" "conta em inglês"
recusar "Como participar" "conta em inglês"
echo "PASS: a conta que escolheu inglês lê o menu em inglês"

[[ "$(trocar_pelo_seletor pt_BR)" == "302" ]] || falhar "o seletor não trocou o idioma da conta"
abrir / >/dev/null
exigir "Como participar" "conta que usou o seletor"
exigir "Sair" "conta que usou o seletor"
echo "PASS: na conta, o seletor grava a escolha e a tela volta ao português"

colocacao=$(hikari_compose -f "$COMPOSE_FILE" exec -T ctfd env PYTHONPATH=/opt/CTFd python - <<'PY' 2>/dev/null | grep -E '^(PASS|FAIL)'
from flask_babel import force_locale
from CTFd import create_app

app = create_app()
with app.test_request_context():
    tela = app.jinja_env.from_string("{{ primeiro | colocacao }} {{ decimo | colocacao }} {{ nenhum | colocacao }}|")
    lugares = {"primeiro": "1st", "decimo": "12th", "nenhum": None}
    with force_locale("pt_BR"):
        portugues = tela.render(**lugares)
    with force_locale("en"):
        ingles = tela.render(**lugares)
print("PASS" if (portugues, ingles) == ("1º 12º |", "1st 12th |") else f"FAIL {portugues!r} {ingles!r}")
PY
)
[[ "$colocacao" == "PASS" ]] || falhar "colocação fora do idioma da tela: ${colocacao:-sem resposta}"
echo "PASS: a colocação sai como 1º em português e 1st em inglês"
