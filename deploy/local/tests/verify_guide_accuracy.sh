#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Verifies that the competitor guide describes the platform that exists.
#
# The guide is the only place where several rules are written down, so a claim
# that drifts from the interface costs competition minutes. Two errors already
# reached the published page: it said nobody competes alone, when a one-person
# team is allowed and the button itself offers it; and it sent people to a
# "SIEM menu" with no counterpart in the product, since the SIEM opens from
# a button.

set -euo pipefail

cd "$(dirname "$0")/../../.."

guia=ctfd/CTFd/plugins/hikari_plugin/templates/hikari-guide.html
tema=ctfd/CTFd/themes/hikari-theme/templates
plugin=ctfd/CTFd/plugins/hikari_plugin/templates
catalogo=ctfd/CTFd/plugins/hikari_plugin/translations/pt_BR/LC_MESSAGES/messages.po

# O guia é escrito com mensagens em inglês; as regras abaixo conferem o texto
# que o competidor lê em português.
guia_pt=$(mktemp)
trap 'rm -f "$guia_pt"' EXIT
python3 deploy/local/tests/lib/texto_em_portugues.py "$guia" "$catalogo" > "$guia_pt"

falhas=0
reprova() { echo "FAIL: $*"; falhas=1; }

# Um rótulo citado no guia tem de existir, com essa grafia, na tela que o guia
# manda o competidor abrir: escrito no template ou como tradução portuguesa de
# uma mensagem que o template marca.
cita_rotulo() {
  local rotulo=$1 arquivo=$2
  grep -qF "$rotulo" "$guia_pt" || { reprova "o guia deixou de citar '$rotulo'"; return; }
  python3 deploy/local/tests/lib/rotulo_na_tela.py "$rotulo" "$arquivo" "$catalogo" \
    || reprova "o guia cita '$rotulo', que não existe em $(basename "$arquivo")"
}

cita_rotulo "Criar equipe, inclusive individual" "$tema/teams/team_enrollment.html"
cita_rotulo "Encontrar equipe"                   "$tema/teams/team_enrollment.html"
cita_rotulo "Solicitar entrada"                  "$plugin/hikari-team-directory.html"
cita_rotulo "Solicitações de entrada"            "$tema/teams/private.html"
cita_rotulo "Convidar usuários"                  "$tema/teams/private.html"
cita_rotulo "Aprovar"                            "$plugin/hikari-team-requests.html"
cita_rotulo "Recusar"                            "$plugin/hikari-team-requests.html"
cita_rotulo "Abrir SIEM"                         "$tema/challenges.html"

# O SIEM não está no menu de navegação; abre por botão. Mandar procurar um item
# de menu inexistente é enviar o competidor para um beco.
grep -qE "menu <strong>SIEM</strong>|pelo menu SIEM" "$guia_pt" \
  && reprova "o guia manda abrir um menu SIEM, que não existe"
grep -qE '>SIEM<' "$tema/components/navbar.html" \
  && reprova "surgiu um item SIEM no menu; o guia precisa voltar a mencioná-lo"

# Competir sozinho é permitido: basta criar a própria equipe.
grep -qF "Competir sozinho é permitido" "$guia_pt" \
  || reprova "o guia não diz que competir sozinho é permitido"
grep -qE "nunca sozinho|sempre em equipe com outras" "$guia_pt" \
  && reprova "o guia voltou a negar a competição individual"

# "Execução" é o vocabulário do painel do operador, não do competidor.
grep -qE "toda a execução|Acompanhe a execução|dados técnicos da execução" "$guia_pt" \
  && reprova "o guia usa 'execução', que é o vocabulário do painel do operador"

# O formato da flag e a insensibilidade a caixa são promessas verificáveis.
grep -qF 'flag{valor}' "$guia_pt" || reprova "o guia não mostra o formato da flag"
grep -qF "Maiúsculas e minúsculas não importam" "$guia_pt" \
  || reprova "o guia não diz que a caixa não importa"

# Medido em produção: 10 mil eventos ficam pesquisáveis em 5s, e a maior onda
# (100.197 eventos) em cerca de 50s. O competidor que resolve o portal e abre o
# desafio seguinte na mesma hora vê a busca enchendo, e precisa saber que isso
# é normal.
grep -qF "chegou primeiro àquela pontuação" "$guia_pt" \
  || reprova "o guia deixou de dizer o critério de desempate que o placar usa"
grep -qF "official_positions" ctfd/CTFd/plugins/hikari_plugin/hikari_live/queries.py \
  || reprova "o placar ao vivo deixou de seguir a ordem do placar oficial que o guia descreve"
grep -qF "levam alguns segundos para entrar no SIEM" "$guia_pt" \
  || reprova "o guia não avisa que a onda nova leva segundos para entrar"

[[ $falhas -eq 0 ]] || exit 1
echo "PASS: cada rótulo e cada regra que o guia cita existe na plataforma"
