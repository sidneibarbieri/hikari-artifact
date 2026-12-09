#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Checks the Hikari-owned artifact files for terms and files that should not
# be shipped in the reproducible package.

set -euo pipefail

cd "$(dirname "$0")/../../.."

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

tracked_files=$(git ls-files | while IFS= read -r path; do
  [[ -e "$path" ]] && printf '%s\n' "$path"
done)

# Terminology and style apply to a file from the moment it is written, not from
# the moment it is committed. Scanning only tracked files let a brand new file
# through in exactly the window where it is most likely to carry a mistake.
# Ignored paths stay out: they never reach the artifact.
reviewable_files=$(git ls-files --cached --others --exclude-standard \
  | while IFS= read -r path; do
      [[ -e "$path" ]] && printf '%s\n' "$path"
    done)

generated_patterns='(^|/)(\.DS_Store|\.env)$|^deploy/local/artifacts/|^(lab|detectionlab)/|data_backup\.zip|(^|/)__pycache__/|\.pyc$'
generated_hits=$(printf '%s\n' "$tracked_files" | grep -E "$generated_patterns" || true)
[[ -z "$generated_hits" ]] || fail "generated or local-only files are tracked:
$generated_hits"
echo "PASS: no generated runtime files are tracked"

hikari_files=$(printf '%s\n' "$reviewable_files" | grep -E \
  '^(README.md|SECURITY.md|Makefile|docs/|deploy/(local|production)/|ctfd/HIKARI.md|ctfd/CTFd/plugins/hikari_|ctfd/CTFd/plugins/hikari_plugin|ctfd/CTFd/themes/hikari-theme/templates/)' || true)

[[ -n "$hikari_files" ]] || fail "no Hikari-owned files found for hygiene scan"

restricted_terms=(
  "USE""NIX"
  "ND""SS"
  "ACM ""CCS"
  "IEEE ""S&P"
  "SIG""COMM"
  "Co""NEXT"
  "Euro""Sys"
  "SB""RC"
  "SB""Seg"
  "Sa""lão"
  "Trilha ""Principal"
  "top""-4"
  "TOP ""4"
  "Best ""Paper"
  "world""-class"
  "pre""mium"
  "su""preme"
  "Su""premo"
  "vend""ável"
  "extra""ordinary"
  "Per""fect"
  "Excel""lent"
  "Let ""me"
  "not ""only"
  "but ""also"
  "does ""not"
  "cur""rent limits"
  "compre""hensive"
  "sea""mless"
  "ro""bust"
  "cutting-""edge"
  "util""ize"
  "leve""rage"
  "Chat""GPT"
  "Cla""ude"
  "Co""dex"
  "\\bLL""M\\b"
  "\\bA""I\\b"
  $'\U0001F680'
  $'\U0001F389'
  $'\U00002728'
)
forbidden_terms=$(IFS='|'; echo "${restricted_terms[*]}")
# Terminology is a property of text. Screenshots, fontes embutidas e outros
# binários casariam com sequências de bytes arbitrárias.
scannable_files=$(printf '%s\n' "$hikari_files" | grep -vE '\.(png|jpg|jpeg|gif|webp|ico|pdf|zip|mp4|woff2?|ttf|otf|gz|tgz|tar|bz2|xz|mo)$')

run_scan() {
  local paths=$1
  local expression=$2
  local scan_result
  local scan_status

  set +e
  scan_result=$(printf '%s\n' "$paths" | xargs rg -n "$expression")
  scan_status=$?
  set -e
  [[ $scan_status -le 1 ]] || fail "scan failed to run (rg exit $scan_status)"
  printf '%s' "$scan_result"
}

term_hits=$(run_scan "$scannable_files" "$forbidden_terms")
[[ -z "$term_hits" ]] || fail "forbidden terms found in Hikari-owned files:
$term_hits"
echo "PASS: naming and style scan is clean"

personal_default_hits=$(run_scan "$scannable_files" 'sidneibarbieri@gmail\\.com')
[[ -z "$personal_default_hits" ]] || fail "personal account data remains in the artifact:\n$personal_default_hits"
echo "PASS: no personal account is seeded by default"

# A regra do print existe para o código que embarca no produto, onde o
# progresso pertence ao log e não à saída padrão. O que vive em deploy/ é
# ferramenta que o operador roda à mão: reporta ao terminal por projeto, e
# nunca entra na imagem — o contexto de construção é ctfd/. O critério é esse,
# e não a presença de uma guarda de main, que só descreve como o arquivo é
# chamado.
shipped_python=$(printf '%s\n' "$scannable_files" | grep -E '^ctfd/.*\.py$')
application_python=$shipped_python

print_hits=$(run_scan "$application_python" "\\bprint\\(")
[[ -z "$print_hits" ]] || fail "print usage remains in Hikari application code:
$print_hits"
echo "PASS: application code reports through the log, not stdout"

# Capturar Exception nunca foi o defeito: engolir é. Um bloco que desfaz o que
# começou e relança torna a falha limpa, e reprová-lo ensinaria o operador a
# ignorar esta conferência. A diferença é invisível para uma expressão regular,
# então quem responde é a árvore sintática.
swallow_hits=$(python3 deploy/local/lib/excecoes_amplas.py $application_python || true)
[[ -z "$swallow_hits" ]] || fail "a broad exception is swallowed instead of re-raised:
$swallow_hits"

# Um script de shell pode embutir Python, que a árvore sintática acima nunca vê.
shell_scripts=$(printf '%s\n' "$scannable_files" | grep -E '\.sh$')
shell_swallow=$(run_scan "$shell_scripts" "except ""Exception:\\s*$")
[[ -z "$shell_swallow" ]] || fail "a shell script embeds a broad exception handler:
$shell_swallow"
echo "PASS: no broad exception is swallowed in Hikari-owned files"

echo
echo "Artifact hygiene verified."
