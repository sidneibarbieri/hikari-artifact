#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Verifies that the messages a competitor reads after submitting an answer are
# written in the language of the competition.
#
# The theme renders response.data.message verbatim, so whatever the API returns
# is what appears on screen. "Correct" and "Incorrect" reach every competitor on
# every submission, which makes them the most read text of the whole event.

set -euo pipefail

cd "$(dirname "$0")/../../.."

falhas=0

exige() {
  local arquivo=$1 trecho=$2 motivo=$3
  grep -qF -- "$trecho" "$arquivo" || { echo "FAIL: $motivo ($arquivo)"; falhas=1; }
}

proibe() {
  local arquivo=$1 trecho=$2 motivo=$3
  grep -qF -- "$trecho" "$arquivo" && { echo "FAIL: $motivo ($arquivo)"; falhas=1; }
  return 0
}

base=ctfd/CTFd/plugins/challenges/__init__.py
api=ctfd/CTFd/api/v1/challenges.py
catalogo=ctfd/CTFd/plugins/hikari_plugin/translations/pt_BR/LC_MESSAGES/messages.po

# O texto de origem é inglês e passa pelo catálogo; o português vive no catálogo.
diz_em_portugues() {
  local origem=$1 esperado=$2 motivo=$3 traduzido
  traduzido=$(PYTHONPATH=deploy/local/tests/lib python3 -c \
    'import sys; from pathlib import Path; from rotulo_na_tela import traducoes; print(traducoes(Path(sys.argv[1])).get(sys.argv[2], ""))' \
    "$catalogo" "$origem")
  [[ "$traduzido" == "$esperado" ]] || { echo "FAIL: $motivo (catálogo: '$traduzido')"; falhas=1; }
}

exige "$base" 'return True, gettext("Correct")'    "a resposta certa não passa pelo catálogo"
exige "$base" 'return False, gettext("Incorrect")' "a resposta errada não passa pelo catálogo"
diz_em_portugues "Correct" "Correto"     "a resposta certa não responde em português"
diz_em_portugues "Incorrect" "Incorreto" "a resposta errada não responde em português"

exige "$api" '"%(num)d attempt left", "%(num)d attempts left", attempts_left' \
  "o aviso de tentativas não concorda com o número"
exige "$catalogo" 'msgstr[0] "Resta %(num)d tentativa"'   "o singular do aviso de tentativas não concorda"
exige "$catalogo" 'msgstr[1] "Restam %(num)d tentativas"' "o plural do aviso de tentativas não está em português"
diz_em_portugues "You have no attempts left on this challenge." "Você não tem mais tentativas neste desafio." \
  "o bloqueio por tentativas não está em português"
diz_em_portugues "Your team has already solved this challenge." "Sua equipe já resolveu este desafio." \
  "o aviso de desafio já resolvido não está em português"
diz_em_portugues "You are submitting flags too fast. Wait a moment." "Você está enviando flags rápido demais. Espere um instante." \
  "o aviso de envio acelerado não está em português"
diz_em_portugues "%(nome)s is paused." "%(nome)s está pausada." "o aviso de competição pausada não está em português"

for ingles in "You have 0 tries remaining" "You already solved this" \
              "You're submitting flags too fast" "You have {} {} remaining"; do
  proibe "$api" "$ingles" "mensagem do CTFd fora do catálogo ainda presente: $ingles"
done

# O guia não pode prometer um limite que a maioria dos desafios não tem.
guia=ctfd/CTFd/plugins/hikari_plugin/templates/hikari-guide.html
guia_pt=$(mktemp)
trap 'rm -f "$guia_pt"' EXIT
python3 deploy/local/tests/lib/texto_em_portugues.py "$guia" "$catalogo" > "$guia_pt"
proibe "$guia_pt" "Cada desafio tem um <strong>número limitado de tentativas</strong>" \
  "o guia afirma que todo desafio limita tentativas"
exige "$guia_pt" "não limitam as tentativas" \
  "o guia não explica que a maioria dos desafios não limita tentativas"

[[ $falhas -eq 0 ]] || exit 1
echo "PASS: o competidor lê o resultado da sua resposta no idioma da tela, e o guia diz a verdade sobre tentativas"
