#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Confere, antes de abrir a prova, que os desafios da largada resolvem só com a
# evidência que a abertura publica.
#
# Um desafio aberto cuja evidência chega numa onda posterior é a pior armadilha
# que uma prova pode ter: o competidor procura no índice o que ainda não foi
# injetado e conclui que a busca dele é que está errada. Conferir com o índice
# completo não pega isso, porque com tudo publicado todo desafio resolve.
#
# O script põe o índice no estado da abertura, confere e devolve o estado que
# encontrou, também quando a conferência reprova.

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

ESPACO_NO_CONTEINER="/tmp/conferencia-largada-$(date +%s)"

abertas=$(hikari_mariadb -N -e \
  "SELECT COUNT(*) FROM hikari_competition_runs WHERE status IN ('scheduled','running','paused');" \
  | tr -d '[:space:]')
if [[ "$abertas" != "0" ]]; then
  echo "ERRO: há execução agendada, em andamento ou pausada. A conferência troca a" >&2
  echo "      evidência do índice e não pode rodar sob uma prova real. Rode numa" >&2
  echo "      instalação de ensaio com o cenário importado." >&2
  exit 1
fi

ativas_antes=$(hikari_mariadb -N -e \
  "SELECT COALESCE(GROUP_CONCAT(id), '') FROM hikari_challenges WHERE logs_activated = 1;" \
  | tr -d '[:space:]')

devolver_estado() {
  hikari_mariadb -e "UPDATE hikari_challenges SET logs_activated = 0;"
  if [[ -n "$ativas_antes" ]]; then
    hikari_mariadb -e "UPDATE hikari_challenges SET logs_activated = 1 WHERE id IN ($ativas_antes);"
  fi
  hikari_compose exec -T -u root ctfd rm -rf "$ESPACO_NO_CONTEINER"
  bash "$SCRIPT_DIR/rebuild_siem_data.sh" > /dev/null
  echo "Estado anterior do índice devolvido."
}
trap devolver_estado EXIT

# A abertura libera as ondas cujo portão não depende de nenhum desafio.
hikari_mariadb -e "
  UPDATE hikari_challenges SET logs_activated = 0;
  UPDATE hikari_challenges hc JOIN challenges c ON c.id = hc.id
     SET hc.logs_activated = 1
   WHERE hc.log_filename IS NOT NULL
     AND c.state = 'visible'
     AND COALESCE(JSON_LENGTH(JSON_EXTRACT(c.requirements, '$.prerequisites')), 0) = 0;"

bash "$SCRIPT_DIR/rebuild_siem_data.sh"

hikari_compose cp "$LOCAL_DIR/curadoria" "ctfd:$ESPACO_NO_CONTEINER"
hikari_compose exec -T ctfd env PYTHONPATH="/opt/CTFd:$ESPACO_NO_CONTEINER" \
  python "$ESPACO_NO_CONTEINER/verificar_solubilidade.py" --somente-largada
echo "Largada conferida: os desafios abertos resolvem com a evidência da abertura."
