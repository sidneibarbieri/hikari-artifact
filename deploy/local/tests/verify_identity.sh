#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Guards the visual identity against regressions:
#   * every text colour of the deployed palette meets WCAG 2.1 AA
#   * public pages show the current mark and favicon
#   * no page points at the emblem and illustrations retired in 1.5.0

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
REPO_DIR=$(cd "$LOCAL_DIR/../.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

TOKENS=/opt/CTFd/CTFd/plugins/hikari_plugin/assets/tokens.css
IMG=/themes/hikari-theme/static/img
MARCA=$IMG/hikari-marca.svg
MARCA_PEQUENA=$IMG/hikari-marca-pequena.svg
MARCAS="$IMG/hikari-marca(-pequena)?\.svg\?v="
RETIRADAS='hikari-sword|hikari-emblem|login-wall'

hikari_compose -f "$COMPOSE_FILE" exec -T ctfd python - "$TOKENS" \
  < "$REPO_DIR/deploy/identidade/conferir_contraste.py"

ASSETS="$REPO_DIR/ctfd/CTFd/plugins/hikari_plugin/assets"
EXCECOES='/(tokens|certificado)\.css:|rgba\(0, ?0, ?0|rgba\(255, ?255, ?255|--(podio|live)-metal|#000 40%|:[0-9]+: \*'
literais=$(grep -nE '#[0-9a-fA-F]{3,6}\b|rgba?\([0-9]' "$ASSETS"/*.css "$ASSETS"/live.js "$ASSETS"/admin-charts.js \
  | grep -vE "$EXCECOES" || true)
[[ -z "$literais" ]] || { echo "FAIL: colours written outside tokens.css:"; echo "$literais"; exit 1; }
echo "PASS: style sheets and charts take every colour from tokens.css"

page=$(mktemp)
trap 'rm -f "$page"' EXIT

for rota in / /login /register; do
  curl -sSL -o "$page" "$CTFD_URL$rota"
  grep -qE "$MARCAS" "$page" \
    || { echo "FAIL: $rota lacks the versioned Hikari mark"; exit 1; }
  if grep -qE "$RETIRADAS" "$page"; then
    echo "FAIL: $rota still references a retired image"; exit 1
  fi
done
echo "PASS: home, login and register show the current mark only"

for rota in / /login /hikari/live /hikari/live/classificacao; do
  curl -sSL -o "$page" "$CTFD_URL$rota"
  sem_versao=$(grep -oE '/plugins/hikari_plugin/assets/[a-z0-9_-]+\.(css|js)[^?a-z0-9_-]' "$page" || true)
  [[ -z "$sem_versao" ]] || { echo "FAIL: $rota links assets without a version: $sem_versao"; exit 1; }
  folhas=$(grep -c 'hikari_plugin/assets/theme\.css' "$page" || true)
  [[ "$folhas" == "1" ]] || { echo "FAIL: $rota loads theme.css $folhas times"; exit 1; }
done
echo "PASS: every plugin asset carries a version and theme.css loads once"

for marca in "$MARCA" "$MARCA_PEQUENA"; do
  tipo=$(curl -sS -o /dev/null -w '%{http_code} %{content_type}' "$CTFD_URL$marca")
  [[ "$tipo" == "200 image/svg+xml"* ]] \
    || { echo "FAIL: $marca served as '$tipo'"; exit 1; }
done
echo "PASS: large and small marks served as SVG"

favicon=$(curl -sS -o /dev/null -w '%{http_code}' \
  "$CTFD_URL/themes/hikari-theme/static/img/favicon.ico")
[[ "$favicon" == "200" ]] || { echo "FAIL: favicon returned $favicon"; exit 1; }
echo "PASS: favicon served"
