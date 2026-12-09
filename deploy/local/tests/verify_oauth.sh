#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Verifies the Hikari Google OAuth invariants:
#   * with HIKARI_GOOGLE_CLIENT_ID unset, the button is NOT rendered on
#     /login or /register (clean slate for reviewers)
#   * the /auth/google/login route exists and refuses to start the flow
#     when no credentials are configured (flashes an error and bounces
#     back to /login instead of redirecting to accounts.google.com)
#
# This script does NOT test the live Google flow: that would require
# real credentials and an outbound network round-trip. It only validates
# that the artifact's default posture is correct.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}

login_page=$(mktemp)
register_page=$(mktemp)
oauth_response=$(mktemp)
trap 'rm -f "$login_page" "$register_page" "$oauth_response"' EXIT

curl -sSL -o "$login_page" "$CTFD_URL/login"
curl -sSL -o "$register_page" "$CTFD_URL/register"

# Detect whether the running CTFd container has OAuth credentials configured.
# When credentials are present the button is intentionally rendered; hide-by-
# default only applies when the environment carries no client ID at all.
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"
ctfd_client_id=$(hikari_compose -f "$COMPOSE_FILE" exec -T ctfd \
  sh -c 'echo "${HIKARI_GOOGLE_CLIENT_ID:-}"' 2>/dev/null || true)

if [[ -z "$ctfd_client_id" ]]; then
  # No credentials — button must be hidden.
  if grep -q 'hikari-auth-google' "$login_page"; then
    echo "FAIL: /login renders the Google OAuth button without credentials"
    exit 1
  fi
  if grep -q 'hikari-auth-google' "$register_page"; then
    echo "FAIL: /register renders the Google OAuth button without credentials"
    exit 1
  fi
  echo "PASS: Google OAuth button hidden when HIKARI_GOOGLE_CLIENT_ID is unset"
else
  # Credentials present — button must be visible.
  if grep -q 'hikari-auth-google' "$login_page"; then
    echo "PASS: Google OAuth button rendered (HIKARI_GOOGLE_CLIENT_ID is set)"
  else
    echo "FAIL: HIKARI_GOOGLE_CLIENT_ID is set but the OAuth button is not rendered"
    exit 1
  fi
fi

# /auth/google/login must exist (route registered).
# When credentials are ABSENT it must bounce back to /login with a flash.
# When credentials are PRESENT it is expected to redirect to Google — the
# live OAuth round-trip is not tested here (requires outbound network).
cookies=$(mktemp); trap 'rm -f "$cookies"' RETURN
location=$(curl -sS -o /dev/null -D - -c "$cookies" "$CTFD_URL/auth/google/login" \
  | grep -i '^location:' | tr -d '\r\n' | awk '{print $2}')

if [[ -z "$ctfd_client_id" ]]; then
  # No credentials — route must gate and redirect back to /login.
  case "$location" in
    */login*)
      echo "PASS: /auth/google/login -> $location when credentials missing"
      ;;
    *accounts.google.com*)
      echo "FAIL: /auth/google/login leaked to Google despite missing credentials"
      exit 1
      ;;
    *)
      echo "FAIL: /auth/google/login unexpected Location: $location"
      exit 1
      ;;
  esac

  # Follow the redirect so the flash message is rendered.
  case "$location" in
    http*) target="$location" ;;
    *) target="$CTFD_URL$location" ;;
  esac
  curl -sSL -b "$cookies" -o "$oauth_response" "$target"
  grep -q 'Login com Google não está configurado' "$oauth_response" \
    || { echo "FAIL: /login after bounce did not surface the not-configured flash"; exit 1; }
  echo "PASS: /login after bounce shows the not-configured flash message"
else
  # Credentials present — redirect to Google is the correct behavior.
  case "$location" in
    *accounts.google.com*)
      echo "PASS: /auth/google/login redirects to Google (credentials are set)"
      ;;
    */login*)
      echo "FAIL: /auth/google/login bounced despite HIKARI_GOOGLE_CLIENT_ID being set"
      exit 1
      ;;
    *)
      echo "FAIL: /auth/google/login unexpected Location: $location"
      exit 1
      ;;
  esac
fi

# Um ID de exemplo, fora do formato que o Google emite, não acende o botão: o
# participante iria parar na página "OAuth client was not found".
botao_de_exemplo=$(hikari_compose -f "$COMPOSE_FILE" exec -T \
  -e HIKARI_GOOGLE_CLIENT_ID=exemplo.apps.googleusercontent.com \
  -e HIKARI_GOOGLE_CLIENT_SECRET=exemplo \
  ctfd env PYTHONPATH=/opt/CTFd python - <<'PY' 2>/dev/null | grep -E '^(PASS|FAIL)'
from CTFd import create_app

app = create_app()
cliente = app.test_client()
html = cliente.get("/login").get_data(as_text=True)
print("FAIL: a placeholder client ID shows the Google button" if "/auth/google/login" in html
      else "PASS: a placeholder client ID keeps the Google button hidden")
with app.app_context():
    from CTFd.models import Users
    admin = Users.query.filter_by(type="admin").first()
with cliente.session_transaction() as sessao:
    sessao["id"] = admin.id
painel = cliente.get("/admin/hikari/competitions").get_data(as_text=True)
print("PASS: the admin panel warns about the malformed client ID" if "hikari-admin-alerta" in painel
      else "FAIL: no warning about the malformed client ID on the admin panel")
PY
)
echo "$botao_de_exemplo"
[[ "$botao_de_exemplo" != *FAIL* && $(grep -c '^PASS' <<< "$botao_de_exemplo") == 2 ]] \
  || { echo "FAIL: malformed Google client ID not rejected and reported"; exit 1; }

# A configured installation must offer the Google button on both entry pages.
# The check runs in a fresh process with well-formed placeholder credentials,
# so it holds whatever the running container was started with.
botao_configurado=$(hikari_compose -f "$COMPOSE_FILE" exec -T \
  -e HIKARI_GOOGLE_CLIENT_ID=123456789012-exemplo0hikari.apps.googleusercontent.com \
  -e HIKARI_GOOGLE_CLIENT_SECRET=exemplo \
  ctfd env PYTHONPATH=/opt/CTFd python - <<'PY' 2>/dev/null | grep -E '^(PASS|FAIL)'
from CTFd import create_app

app = create_app()
cliente = app.test_client()
for pagina in ("/login", "/register"):
    html = cliente.get(pagina).get_data(as_text=True)
    tem_botao = 'class="jbtn jbtn-secondary hikari-auth-google"' in html and "/auth/google/login" in html
    print(f"PASS: {pagina} offers Google sign-in when configured" if tem_botao
          else f"FAIL: {pagina} lost the Google button although credentials are set")
PY
)
echo "$botao_configurado"
[[ "$(grep -c '^PASS' <<< "$botao_configurado")" == 2 ]] \
  || { echo "FAIL: the Google button is missing from a configured installation"; exit 1; }

# With registration closed, Google only signs in existing accounts. A competition
# that opens registration on the day must not gain accounts before it through
# the Google button. Google itself is simulated: only the platform's decision
# is under test.
cadastro_fechado=$(hikari_compose -f "$COMPOSE_FILE" exec -T ctfd env PYTHONPATH=/opt/CTFd python - <<'PY' 2>/dev/null | grep -E '^(PASS|FAIL)'
from unittest import mock
from CTFd import create_app

app = create_app()
with app.app_context():
    from CTFd.models import Users, db
    from CTFd.utils import get_config, set_config
    from CTFd.plugins.hikari_plugin.hikari_auth import views

    email = "oauth-cadastro-fechado@example.com"
    resposta_do_token = mock.Mock(status_code=200, json=lambda: {"access_token": "simulado"})
    perfil = mock.Mock(status_code=200, json=lambda: {"email": email, "email_verified": True, "name": "Teste OAuth"})
    original = get_config("registration_visibility")

    def entrar_pelo_google():
        cliente = app.test_client()
        with cliente.session_transaction() as sessao:
            sessao[views.STATE_SESSION_KEY] = "estado"
        with mock.patch.object(views, "_provider_config", return_value={"client_id": "x", "client_secret": "y"}), \
             mock.patch.object(views.requests, "post", return_value=resposta_do_token), \
             mock.patch.object(views.requests, "get", return_value=perfil):
            return cliente.get("/auth/google/callback?state=estado&code=simulado")

    try:
        set_config("registration_visibility", "private")
        entrar_pelo_google()
        criada = Users.query.filter_by(email=email).first()
        print("FAIL: Google created an account with registration closed" if criada
              else "PASS: with registration closed, Google creates no account")
        set_config("registration_visibility", "public")
        entrar_pelo_google()
        criada = Users.query.filter_by(email=email).first()
        print("PASS: with registration open, Google creates the account" if criada
              else "FAIL: with registration open, Google did not create the account")
    finally:
        Users.query.filter_by(email=email).delete()
        db.session.commit()
        set_config("registration_visibility", original or "public")
PY
)
echo "$cadastro_fechado"
[[ "$(grep -c '^PASS' <<< "$cadastro_fechado")" == 2 ]] \
  || { echo "FAIL: the Google sign-up check against registration failed"; exit 1; }

echo "OAuth defaults verified."
