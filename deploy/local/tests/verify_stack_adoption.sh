#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# The competition and the training instance can run side by side on one server.
# Scripts that adopt the running stack must never pick one of them by chance:
# a production backup once went to the training database that way. This test
# replaces docker with a stub that reports the stacks and checks each case.

set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)

stub=$(mktemp -d)
trap 'rm -rf "$stub"' EXIT

running_stacks() {
  {
    echo '#!/usr/bin/env bash'
    echo "if [[ \"\$1\" == ps ]]; then printf '%s\\n' $*; exit 0; fi"
    echo 'if [[ "$1" == inspect ]]; then case "$2" in'
    echo "  prova*) echo \"hikari|$LOCAL_DIR/docker-compose.yml,/srv/production.yml\" ;;"
    echo "  treino*) echo \"hikaritreino|$LOCAL_DIR/docker-compose.yml,/srv/treino.yml\" ;;"
    echo 'esac; exit 0; fi'
    echo 'exit 0'
  } > "$stub/docker"
  chmod +x "$stub/docker"
}

adopted() {
  env -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME PATH="$stub:$PATH" "$@" \
    bash -c "source '$LOCAL_DIR/lib/compose.sh' && echo \"\${COMPOSE_PROJECT_NAME:-}|\$COMPOSE_FILE\"" 2>&1
}

expect() {
  local description=$1 expected=$2 actual=$3
  if [[ "$actual" == *"$expected"* ]]; then
    echo "PASS: $description"
  else
    echo "FAIL: $description (got: $actual)"
    exit 1
  fi
}

running_stacks prova1 treino1 prova2
expect "two stacks and no project named: refuses to guess" \
  "more than one Hikari stack is running" "$(adopted || true)"
expect "two stacks, project hikari: adopts the competition" \
  "hikari|$LOCAL_DIR/docker-compose.yml:/srv/production.yml" "$(adopted COMPOSE_PROJECT_NAME=hikari)"
expect "two stacks, project hikaritreino: adopts the training instance" \
  "hikaritreino|$LOCAL_DIR/docker-compose.yml:/srv/treino.yml" "$(adopted COMPOSE_PROJECT_NAME=hikaritreino)"

running_stacks prova1 prova2
expect "one stack: adopts it without a name" \
  "hikari|$LOCAL_DIR/docker-compose.yml:/srv/production.yml" "$(adopted)"

running_stacks
expect "no stack running: falls back to the development file" \
  "|$LOCAL_DIR/docker-compose.yml" "$(adopted)"
