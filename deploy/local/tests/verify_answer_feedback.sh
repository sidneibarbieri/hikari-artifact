#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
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

exige "$base" 'return True, "Correto"'   "a resposta certa não responde em português"
exige "$base" 'return False, "Incorreto"' "a resposta errada não responde em português"
proibe "$base" 'return True, "Correct"'   "a resposta certa ainda responde em inglês"
proibe "$base" 'return False, "Incorrect"' "a resposta errada ainda responde em inglês"

exige "$api" 'Resta 1 tentativa'          "o singular do aviso de tentativas não concorda"
exige "$api" 'Restam {attempts_left} tentativas' "o plural do aviso de tentativas não está em português"
exige "$api" 'Você não tem mais tentativas'      "o bloqueio por tentativas não está em português"
exige "$api" 'Sua equipe já resolveu este desafio' "o aviso de desafio já resolvido não está em português"
exige "$api" 'enviando flags rápido demais'      "o aviso de envio acelerado não está em português"
exige "$api" 'está pausada.'                     "o aviso de competição pausada não está em português"

for ingles in "You have 0 tries remaining" "You already solved this" \
              "You're submitting flags too fast" "You have {} {} remaining"; do
  proibe "$api" "$ingles" "mensagem em inglês ainda presente: $ingles"
done

# O guia não pode prometer um limite que a maioria dos desafios não tem.
guia=ctfd/CTFd/plugins/hikari_plugin/templates/hikari-guide.html
proibe "$guia" "Cada desafio tem um <strong>número limitado de tentativas</strong>" \
  "o guia afirma que todo desafio limita tentativas"
exige "$guia" "não limitam as tentativas" \
  "o guia não explica que a maioria dos desafios não limita tentativas"

[[ $falhas -eq 0 ]] || exit 1
echo "PASS: o competidor lê o resultado da sua resposta em português, e o guia diz a verdade sobre tentativas"
