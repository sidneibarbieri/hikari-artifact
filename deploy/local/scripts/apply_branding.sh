#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
# Applies the deployment brand on top of the CTFd defaults:
#   * rewrites the index page so the CTFd hero and social icons are gone
#   * sets theme_footer to hide the upstream "Powered by CTFd" footer and
#     render a short branded footer in its place
# Idempotent: re-running with no changes is a no-op.

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
IDENTIDADE="$SCRIPT_DIR/../../../ctfd/CTFd/plugins/hikari_plugin/hikari_version/__init__.py"

# A marca e o slogan têm uma fonte só, a mesma que as telas usam. A página
# inicial é conteúdo gravado no banco, não template, e por isso recebe os dois
# valores aqui, na hora de ser escrita.
constante() {
  python3 - "$IDENTIDADE" "$1" <<'LEITOR'
import ast
import sys

caminho, nome = sys.argv[1], sys.argv[2]
for no in ast.parse(open(caminho, encoding="utf-8").read()).body:
    if isinstance(no, ast.Assign) and any(getattr(alvo, "id", None) == nome for alvo in no.targets):
        print(ast.literal_eval(no.value))
        break
else:
    raise SystemExit(f"constante {nome} ausente em {caminho}")
LEITOR
}

MARCA=$(constante MARCA)
SLOGAN=$(constante SLOGAN)
SLOGAN_NA_FRASE="$(printf '%s' "${SLOGAN:0:1}" | tr '[:lower:]' '[:upper:]')${SLOGAN:1}"

CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_EMAIL=${ADMIN_EMAIL:-admin@hikari.local}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}

INDEX_CONTENT='<main class="hikari-landing">
  <section class="hikari-hero" aria-labelledby="hikari-home-title">
    <img class="hikari-hero-mark" src="/themes/hikari-theme/static/img/hikari-emblem.png" alt="" aria-hidden="true">
    <p class="hikari-eyebrow">__SLOGAN_NA_FRASE__</p>
    <h1 id="hikari-home-title" class="hikari-wordmark">__MARCA__</h1>
    <p class="hikari-strapline">Caça a ameaças gamificada para equipes de defesa.</p>
    <p class="hikari-tagline">
      Laboratório de operações defensivas. Os analistas caçam ameaças
      em fluxos de eventos ao vivo. Evidências são liberadas
      progressivamente conforme os desafios caem, e cada ação é registrada
      como dado de pesquisa atribuído.
    </p>
    <nav class="hikari-actions" aria-label="Ações principais">
      <a class="hikari-action hikari-action-primary" href="/challenges">Entrar no laboratório</a>
      <a class="hikari-action hikari-action-secondary" href="/hikari/siem">Abrir o SIEM</a>
      <a class="hikari-action hikari-action-secondary" href="/hikari/live">Placar ao vivo</a>
    </nav>
  </section>
  <section class="hikari-support" aria-label="Escopo da plataforma">
    <div class="hikari-support-inner">
      <div class="hikari-support-item">
        <span>Competir</span>
        <p>Equipes liberam telemetria do adversário e submetem indicadores como respostas aos desafios.</p>
      </div>
      <div class="hikari-support-item">
        <span>Caçar</span>
        <p>Analistas investigam no Kibana por um gateway que atribui cada consulta.</p>
      </div>
      <div class="hikari-support-item">
        <span>Estudar</span>
        <p>Pesquisadores analisam atividades atribuídas, questionários e exportações.</p>
      </div>
    </div>
  </section>
</main>'

FEEDBACK_CONTENT='<main class="hikari-landing hikari-landing-compact">
  <section class="hikari-hero" aria-labelledby="hikari-feedback-title">
    <img class="hikari-hero-mark" src="/themes/hikari-theme/static/img/hikari-emblem.png" alt="" aria-hidden="true">
    <p class="hikari-eyebrow">Instrumento de pesquisa</p>
    <h1 id="hikari-feedback-title" class="hikari-wordmark">Feedback</h1>
    <p class="hikari-strapline">Registro local para análise da competição.</p>
    <p class="hikari-tagline">
      O questionário fica hospedado na plataforma para que as respostas
      permaneçam vinculadas ao participante, à equipe e ao exercício. Os
      itens registram carga de trabalho, usabilidade, competências,
      etapas investigadas e observações qualitativas.
    </p>
    <nav class="hikari-actions" aria-label="Acessar o questionário">
      <a class="hikari-action hikari-action-primary" href="/hikari/feedback">Abrir o questionário</a>
    </nav>
  </section>
</main>'

THEME_FOOTER='<style>
footer.footer { display: none; }
.hikari-footer {
  padding: 1.25rem 1rem;
  text-align: center;
  color: var(--hikari-text-muted);
  font-size: 0.8rem;
  letter-spacing: 0.04em;
  border-top: 1px solid var(--hikari-border);
}
.hikari-footer strong { color: var(--hikari-text); font-weight: 600; }
</style>
<div class="hikari-footer">
  <strong>__MARCA__</strong> &middot; __SLOGAN__ &middot; construído sobre CTFd
</div>'

INDEX_CONTENT=${INDEX_CONTENT//__SLOGAN_NA_FRASE__/$SLOGAN_NA_FRASE}
INDEX_CONTENT=${INDEX_CONTENT//__MARCA__/$MARCA}
THEME_FOOTER=${THEME_FOOTER//__MARCA__/$MARCA}
THEME_FOOTER=${THEME_FOOTER//__SLOGAN__/$SLOGAN}

cookie_jar=$(mktemp)
trap 'rm -f "$cookie_jar" /tmp/hikari-brand-*' EXIT

page=/tmp/hikari-brand-login.html
curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$page" "$CTFD_URL/login"
nonce=$(grep -oE 'name="nonce"[^>]*value="[^"]+"' "$page" \
  | head -1 | sed -E 's/.*value="([^"]+)".*/\1/')
code=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" -o /dev/null -w '%{http_code}' \
  -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_EMAIL" \
  --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$nonce")
[[ "$code" == "302" ]] || { echo "admin login returned $code"; exit 1; }

page=/tmp/hikari-brand-admin.html
curl -sS -c "$cookie_jar" -b "$cookie_jar" -o "$page" -L "$CTFD_URL/admin"
csrf=$(grep -oE "'csrfNonce':[[:space:]]*\"[^\"]+\"" "$page" \
  | head -1 | sed -E 's/.*"([^"]+)".*/\1/')
[[ -n "$csrf" ]] || { echo "no CSRF nonce"; exit 1; }

# Find the existing index page (route == 'index').
pages=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" "$CTFD_URL/api/v1/pages")
index_id=$(echo "$pages" | jq -r '.data[] | select(.route=="index") | .id' | head -1)
[[ -n "$index_id" ]] \
  || { echo "could not find index page; setup wizard not yet run?"; exit 1; }

current=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
  "$CTFD_URL/api/v1/pages/$index_id" | jq -r '.data.content // ""')

if [[ "$current" != "$INDEX_CONTENT" ]]; then
  response=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
    -H "Content-Type: application/json" -H "Csrf-Token: $csrf" \
    -X PATCH "$CTFD_URL/api/v1/pages/$index_id" \
    -d "$(jq -cn --arg c "$INDEX_CONTENT" --arg titulo "$MARCA" \
      '{title:$titulo,route:"index",content:$c,format:"html",draft:false,hidden:false,auth_required:false}')")
  success=$(echo "$response" | jq -r '.success')
  [[ "$success" == "true" ]] \
    || { echo "FAIL: page patch returned $response"; exit 1; }
  echo "index page updated"
else
  echo "index page already up to date"
fi

feedback_id=$(echo "$pages" | jq -r '.data[] | select(.route=="feedback") | .id' | head -1)
if [[ -n "$feedback_id" ]]; then
  feedback_page=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" "$CTFD_URL/api/v1/pages/$feedback_id")
  current_feedback=$(jq -r '.data.content // ""' <<<"$feedback_page")
  # A página fica fora do menu: o menu já leva direto ao questionário, e dois
  # itens para o mesmo destino ("Feedback" e "Questionário") confundiam.
  if [[ "$current_feedback" != "$FEEDBACK_CONTENT" || "$(jq -r '.data.hidden' <<<"$feedback_page")" != "true" ]]; then
    response=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
      -H "Content-Type: application/json" -H "Csrf-Token: $csrf" \
      -X PATCH "$CTFD_URL/api/v1/pages/$feedback_id" \
      -d "$(jq -cn --arg c "$FEEDBACK_CONTENT" \
        '{title:"Feedback",route:"feedback",content:$c,format:"html",draft:false,hidden:true,auth_required:false}')")
    success=$(echo "$response" | jq -r '.success')
    [[ "$success" == "true" ]] \
      || { echo "FAIL: feedback page patch returned $response"; exit 1; }
    echo "feedback page updated"
  else
    echo "feedback page already up to date"
  fi
else
  response=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
    -H "Content-Type: application/json" -H "Csrf-Token: $csrf" \
    -X POST "$CTFD_URL/api/v1/pages" \
    -d "$(jq -cn --arg c "$FEEDBACK_CONTENT" \
      '{title:"Feedback",route:"feedback",content:$c,format:"html",draft:false,hidden:true,auth_required:false}')")
  success=$(echo "$response" | jq -r '.success')
  [[ "$success" == "true" ]] \
    || { echo "FAIL: feedback page create returned $response"; exit 1; }
  echo "feedback page created"
fi

# theme_footer config — same idempotency dance as theme_header.
current_footer=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
  "$CTFD_URL/api/v1/configs/theme_footer" | jq -r '.data.value // ""')

if [[ "$current_footer" != "$THEME_FOOTER" ]]; then
  if [[ -z "$current_footer" ]]; then
    response=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
      -H "Content-Type: application/json" -H "Csrf-Token: $csrf" \
      -X POST "$CTFD_URL/api/v1/configs" \
      -d "$(jq -cn --arg v "$THEME_FOOTER" '{key:"theme_footer",value:$v}')")
  else
    response=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
      -H "Content-Type: application/json" -H "Csrf-Token: $csrf" \
      -X PATCH "$CTFD_URL/api/v1/configs/theme_footer" \
      -d "$(jq -cn --arg v "$THEME_FOOTER" '{value:$v}')")
  fi
  success=$(echo "$response" | jq -r '.success')
  [[ "$success" == "true" ]] \
    || { echo "FAIL: theme_footer update returned $response"; exit 1; }
  echo "theme_footer updated"
else
  echo "theme_footer already up to date"
fi

response=$(curl -sS -c "$cookie_jar" -b "$cookie_jar" \
  -H "Content-Type: application/json" -H "Csrf-Token: $csrf" \
  -X PATCH "$CTFD_URL/api/v1/configs" \
  -d '{"UPDATE_CHECK":"false"}')
success=$(echo "$response" | jq -r '.success')
[[ "$success" == "true" ]] \
  || { echo "FAIL: update check disable returned $response"; exit 1; }

echo "update banner disabled"

echo "branding applied"
