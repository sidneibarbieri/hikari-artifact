#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Restores one production checkpoint. This replaces competition data.

set -euo pipefail

ARCHIVE=${1:-}
CONFIRM=${2:-}
if [[ -z "$ARCHIVE" || "$CONFIRM" != "--yes" ]]; then
  echo "usage: $0 <checkpoint.zip> --yes" >&2
  exit 2
fi
[[ -f "$ARCHIVE" ]] || { echo "checkpoint not found: $ARCHIVE" >&2; exit 2; }

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# O treino do minicurso roda no mesmo servidor; sem projeto definido, a stack
# da prova é a que o arquivo de ambiente da produção nomeia.
if [[ -z "${COMPOSE_PROJECT_NAME:-}" && -r "$SCRIPT_DIR/.compose.env" ]]; then
  COMPOSE_PROJECT_NAME=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' "$SCRIPT_DIR/.compose.env" | tr -d '"')
  export COMPOSE_PROJECT_NAME
fi
source "$SCRIPT_DIR/../local/lib/compose.sh"
COMPOSE_FILE=${HIKARI_COMPOSE_FILE:-"$SCRIPT_DIR/docker-compose.production.yml"}
BASE_COMPOSE_FILE=${HIKARI_COMPOSE_BASE_FILE:-"$SCRIPT_DIR/../local/docker-compose.yml"}
COMPOSE_ENV="$SCRIPT_DIR/.compose.env"

[[ -f "$COMPOSE_ENV" ]] || { echo "compose environment not found: $COMPOSE_ENV" >&2; exit 1; }
[[ -f "$BASE_COMPOSE_FILE" ]] || { echo "compose base file not found: $BASE_COMPOSE_FILE" >&2; exit 1; }
# Recovery is attempted on the worst day, so an unreadable environment file has
# to say what is wrong rather than abort on a cryptic "command not found".
if ! (set -a; source "$COMPOSE_ENV"); then
  echo "the environment file could not be read: $COMPOSE_ENV" >&2
  echo "a value containing spaces has to be quoted, as in KEY=\"-Xms4g -Xmx4g\"" >&2
  exit 1
fi
# O arquivo de ambiente fixa COMPOSE_PROJECT_NAME=hikari e CTFD_PORT=8000. Lido
# depois, ele sobrepunha o que o operador pediu: uma restauração apontada para
# um projeto de ensaio caiu sobre a produção. O que já veio definido vence.
definido_pelo_operador=$(export -p)
set -a
source "$COMPOSE_ENV"
set +a
eval "$definido_pelo_operador"
COMPOSE_PROJECT_NAME=${COMPOSE_PROJECT_NAME:-hikari}

[[ -n "${DATABASE_PASSWORD:-}" ]] \
  || { echo "DATABASE_PASSWORD is missing from $COMPOSE_ENV" >&2; exit 1; }

BACKUP_DIR=${HIKARI_BACKUP_DIR:-/opt/hikari/backups}

workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT
unzip -q "$ARCHIVE" -d "$workdir"
for required_file in ctfd.sql uploads.tar elasticsearch-repository.tar manifest.json; do
  [[ -f "$workdir/$required_file" ]] || { echo "checkpoint missing $required_file" >&2; exit 1; }
done

compose() {
  hikari_compose \
    -p "$COMPOSE_PROJECT_NAME" \
    -f "$BASE_COMPOSE_FILE" \
    -f "$COMPOSE_FILE" \
    --env-file "$COMPOSE_ENV" \
    "$@"
}

restore_id=$(date -u +%Y%m%dT%H%M%SZ)
restore_path="$BACKUP_DIR/elasticsearch/restore/$restore_id"
restore_repository="hikari_restore_$restore_id"
snapshot_indices="competition1,hikari-activity"
mkdir -p "$restore_path"
tar -C "$restore_path" -xf "$workdir/elasticsearch-repository.tar"
docker run --rm -v "$restore_path":/snapshot alpine:3.22 \
  chown -R 1000:0 /snapshot

echo "Restaurando no projeto Compose: $COMPOSE_PROJECT_NAME"
echo "Stopping CTFd while competition data is restored."
compose stop ctfd

echo "Restoring uploaded evidence."
compose run --rm --no-deps --entrypoint sh ctfd -c \
  'find /var/uploads -mindepth 1 -delete'
compose run --rm --no-deps --entrypoint sh ctfd -c \
  'tar -C /var/uploads -xpf -' < "$workdir/uploads.tar"

echo "Restoring MariaDB."
compose exec -T db mariadb -uroot -p"$DATABASE_PASSWORD" -e \
  'DROP DATABASE IF EXISTS ctfd; CREATE DATABASE ctfd CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;'
compose exec -T db mariadb -uctfd -p"$DATABASE_PASSWORD" ctfd < "$workdir/ctfd.sql"
compose exec -T cache redis-cli FLUSHALL >/dev/null

echo "Restoring Elasticsearch indices."
compose exec -T elasticsearch curl -fsS -X PUT \
  -H 'Content-Type: application/json' \
  "http://localhost:9200/_snapshot/$restore_repository" \
  -d "{\"type\":\"fs\",\"settings\":{\"location\":\"restore/$restore_id\"}}" >/dev/null
compose exec -T elasticsearch curl -fsS -X DELETE \
  "http://localhost:9200/$snapshot_indices?ignore_unavailable=true" >/dev/null
compose exec -T elasticsearch curl -fsS -X POST \
  -H 'Content-Type: application/json' \
  "http://localhost:9200/_snapshot/$restore_repository/snapshot/_restore?wait_for_completion=true" \
  -d "{\"indices\":\"$snapshot_indices\",\"include_global_state\":false}" >/dev/null

compose up -d ctfd
compose exec -T elasticsearch curl -fsS -X DELETE \
  "http://localhost:9200/_snapshot/$restore_repository" >/dev/null
rm -rf "$restore_path"

# O painel do SIEM vem do checkpoint junto com os eventos. Restaurar os dados e
# deixar o competidor sem painel seria devolver metade da plataforma.
if [[ -f "$workdir/kibana-saved-objects.ndjson" ]]; then
  echo "Restoring the SIEM dashboard."
  compose exec -T kibana curl -fsS -X POST \
    -H 'kbn-xsrf: true' \
    -F 'file=@-;filename=kibana-saved-objects.ndjson' \
    "http://localhost:5601${KIBANA_BASE_PATH:-/hikari/kibana}/api/saved_objects/_import?overwrite=true" \
    < "$workdir/kibana-saved-objects.ndjson" >/dev/null \
    && echo "  dashboard restored" \
    || echo "  WARNING: the dashboard could not be imported; import kibana-saved-objects.ndjson by hand" >&2
else
  echo "This checkpoint predates dashboard backup; re-import the SIEM dashboard by hand." >&2
fi

echo "Restore complete. Open the platform and confirm the SIEM opens with data."
