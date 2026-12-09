#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Abre a prova num teste pelo mesmo caminho que produção usa: uma execução
# criada e iniciada em Execuções, que libera as ondas iniciais.
#
# Os testes abriam a prova por uma rota administrativa antiga, que liberava as
# ondas fora de qualquer execução. A rota saiu porque um clique nela durante uma
# prova real duplicaria a evidência; testar por ela era testar um caminho que o
# operador não tem.
#
# Requer CTFD_URL e hikari_mariadb (deploy/local/lib/compose.sh).

execucao_nonce_da_pagina() {
  grep -oE 'name="nonce"[^>]*value="[^"]+"' "$1" | head -1 | sed -E 's/.*value="([^"]+)".*/\1/'
}

execucao_acao() {
  local jar=$1 caminho=$2 pagina
  shift 2
  pagina=$(mktemp)
  curl -sS -c "$jar" -b "$jar" -o "$pagina" "$CTFD_URL/admin/hikari/competitions"
  curl -sS -c "$jar" -b "$jar" -o /dev/null -w '%{http_code}' -X POST "$CTFD_URL$caminho" \
    --data-urlencode "nonce=$(execucao_nonce_da_pagina "$pagina")" "$@"
  rm -f "$pagina"
}

execucao_situacao() {
  hikari_mariadb -N -B -e "SELECT status FROM hikari_competition_runs WHERE id=$1;" | tr -d '[:space:]'
}

encerrar_execucoes_abertas() {
  local jar=$1 abertas
  abertas=$(hikari_mariadb -N -B -e \
    "SELECT CONCAT(id, ':', status) FROM hikari_competition_runs WHERE status IN ('scheduled','running','paused');")
  for execucao in $abertas; do
    case "${execucao#*:}" in
      scheduled) execucao_acao "$jar" "/admin/hikari/competitions/${execucao%%:*}/cancel" > /dev/null ;;
      *) execucao_acao "$jar" "/admin/hikari/competitions/${execucao%%:*}/finish" > /dev/null ;;
    esac
  done
  abertas=$(hikari_mariadb -N -B -e \
    "SELECT COUNT(*) FROM hikari_competition_runs WHERE status IN ('scheduled','running','paused');" | tr -d '[:space:]')
  [[ "$abertas" == "0" ]] || { echo "FAIL: restaram $abertas execução(ões) abertas" >&2; return 1; }
}

# Imprime o identificador da execução iniciada.
iniciar_execucao_de_teste() {
  local jar=$1 chave=$2 modalidade codigo id
  encerrar_execucoes_abertas "$jar"
  modalidade=$(hikari_mariadb -N -B -e "SELECT value FROM config WHERE \`key\`='user_mode';" | tr -d '[:space:]')
  codigo=$(execucao_acao "$jar" "/admin/hikari/competitions" \
    --data-urlencode "key=$chave" --data-urlencode "name=Teste $chave" \
    --data-urlencode "scoring_mode=${modalidade:-teams}" \
    --data-urlencode "duration_hours=1" --data-urlencode "duration_minutes=0")
  [[ "$codigo" == "302" ]] || { echo "FAIL: criar a execução de teste respondeu $codigo" >&2; return 1; }
  id=$(hikari_mariadb -N -B -e "SELECT id FROM hikari_competition_runs WHERE \`key\`='$chave';" | tr -d '[:space:]')
  [[ -n "$id" ]] || { echo "FAIL: a execução de teste não foi gravada" >&2; return 1; }
  codigo=$(execucao_acao "$jar" "/admin/hikari/competitions/$id/start" --data-urlencode "start_mode=now")
  [[ "$(execucao_situacao "$id")" == "running" ]] \
    || { echo "FAIL: a execução de teste ficou $(execucao_situacao "$id") após o início ($codigo)" >&2; return 1; }
  echo "$id"
}
