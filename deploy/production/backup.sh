#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Captures a recoverable production checkpoint without stopping the competition.

set -euo pipefail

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

[[ -f "$COMPOSE_FILE" ]] || { echo "compose file not found: $COMPOSE_FILE" >&2; exit 1; }
[[ -f "$BASE_COMPOSE_FILE" ]] || { echo "compose base file not found: $BASE_COMPOSE_FILE" >&2; exit 1; }
[[ -f "$COMPOSE_ENV" ]] || { echo "compose environment not found: $COMPOSE_ENV" >&2; exit 1; }

# A value edited by hand without quotes turns into a command here and aborts
# the whole checkpoint, which is how three days of backups were lost in silence.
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

for required_variable in DATABASE_PASSWORD HIKARI_BACKUP_DIR; do
  [[ -n "${!required_variable:-}" ]] \
    || { echo "$required_variable is missing from $COMPOSE_ENV" >&2; exit 1; }
done

BACKUP_DIR=${HIKARI_BACKUP_DIR:-/opt/hikari/backups}
RETENTION_DAYS=${RETENTION_DAYS:-14}

mkdir -p "$BACKUP_DIR"
stamp=$(date -u +%Y%m%dT%H%M%SZ)
archive="$BACKUP_DIR/hikari-$stamp.zip"
snapshot="hikari_$stamp"
repository="hikari_checkpoint_$stamp"
workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT

compose() {
  hikari_compose \
    -p "$COMPOSE_PROJECT_NAME" \
    -f "$BASE_COMPOSE_FILE" \
    -f "$COMPOSE_FILE" \
    --env-file "$COMPOSE_ENV" \
    "$@"
}

echo "creating checkpoint: $archive"
echo "  - dumping MariaDB"
compose exec -T db mariadb-dump \
  -uctfd -p"$DATABASE_PASSWORD" --single-transaction --routines --triggers ctfd \
  > "$workdir/ctfd.sql"

echo "  - copying uploaded evidence"
compose exec -T ctfd tar -C /var/uploads -cf - . > "$workdir/uploads.tar"

echo "  - snapshotting Elasticsearch indices"
snapshot_indices="competition1,hikari-activity"
compose exec -T elasticsearch curl -fsS \
  "http://localhost:9200/_resolve/index/$snapshot_indices" >/dev/null
compose exec -T elasticsearch curl -fsS -X PUT \
  -H 'Content-Type: application/json' \
  "http://localhost:9200/_snapshot/$repository" \
  -d "{\"type\":\"fs\",\"settings\":{\"location\":\"checkpoints/$snapshot\"}}" >/dev/null
compose exec -T elasticsearch curl -fsS -X PUT \
  -H 'Content-Type: application/json' \
  "http://localhost:9200/_snapshot/$repository/snapshot?wait_for_completion=true" \
  -d "{\"indices\":\"$snapshot_indices\",\"include_global_state\":false}" \
  > "$workdir/elasticsearch-snapshot.json"
tar -C "$BACKUP_DIR/elasticsearch/checkpoints/$snapshot" -cf \
  "$workdir/elasticsearch-repository.tar" .

# O painel do SIEM não mora nos índices da competição: vive nos objetos salvos
# do Kibana, num índice de sistema que o snapshot acima não cobre. Sem esta
# exportação, uma restauração devolve os eventos e não devolve o painel — e o
# painel é ferramenta de trabalho do competidor, não enfeite.
echo "  - exporting Kibana saved objects"
compose exec -T kibana curl -fsS -X POST \
  -H 'kbn-xsrf: true' -H 'Content-Type: application/json' \
  "http://localhost:5601${KIBANA_BASE_PATH:-/hikari/kibana}/api/saved_objects/_export" \
  -d '{"type":["index-pattern","search","visualization","dashboard","config"],"includeReferencesDeep":true}' \
  > "$workdir/kibana-saved-objects.ndjson"
saved_objects=$(grep -c '"type"' "$workdir/kibana-saved-objects.ndjson" || true)
echo "    $saved_objects objects"

printf '%s\n' \
  '{' \
  "  \"created_at\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"," \
  '  "database_dump": "ctfd.sql",' \
  '  "uploads_archive": "uploads.tar",' \
  '  "elasticsearch_repository_archive": "elasticsearch-repository.tar",' \
  '  "elasticsearch_snapshot": "snapshot",' \
  '  "kibana_saved_objects": "kibana-saved-objects.ndjson"' \
  '}' > "$workdir/manifest.json"

(cd "$workdir" && zip -q -r "$archive" .)
chmod 600 "$archive"
compose exec -T elasticsearch curl -fsS -X DELETE \
  "http://localhost:9200/_snapshot/$repository" >/dev/null
rm -rf "$BACKUP_DIR/elasticsearch/checkpoints/$snapshot"
find "$BACKUP_DIR" -maxdepth 1 -name 'hikari-*.zip' -mtime +"$RETENTION_DAYS" -delete

# A checkpoint is only worth having if it carries the competition. Counting the
# challenges here turns a silent empty archive into a failure at creation time,
# when it can still be fixed, rather than at recovery time, when it cannot.
challenge_rows=$(grep -c 'INSERT INTO `challenges`' "$workdir/ctfd.sql" || true)
if [[ "$challenge_rows" == "0" ]]; then
  echo "checkpoint holds no challenges: $archive" >&2
  echo "refusing to record it as a usable recovery point" >&2
  exit 1
fi

size=$(du -h "$archive" | cut -f1)
printf '{"created_at": "%s", "archive": "%s", "size": "%s"}\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$archive" "$size" > "$BACKUP_DIR/ultimo-checkpoint.json"
echo "checkpoint complete: $archive ($size)"
echo "Elasticsearch snapshot included in checkpoint archive."
