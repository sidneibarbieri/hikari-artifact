#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Substitui o cenário instalado pelo de um pacote, com as guardas que a troca
# manual dependia de alguém lembrar.
#
# A troca apaga os desafios instalados. Por isso ela se recusa a rodar com
# execução agendada ou em andamento, e se recusa a apagar desafios que já
# receberam submissões: uma edição jogada é registro de pesquisa, e sai pelo
# arquivamento (archive_edition.sh --nova-edicao), não por aqui.
#
# Uso: deploy/local/scripts/substituir_cenario.sh caminho/do/pacote.zip

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

PACOTE=$(cd "$(dirname "${1:?informe o pacote}")" && pwd)/$(basename "$1")
[[ -r "$PACOTE" ]] || { echo "ERRO: pacote ilegível: $PACOTE" >&2; exit 1; }
NO_CONTEINER="/tmp/cenario-$(date +%s).zip"

contar() {
  hikari_mariadb -N -e "SELECT COUNT(*) FROM $1;" | tr -d '[:space:]'
}

recusar_se_houver_prova() {
  local abertas
  abertas=$(hikari_mariadb -N -e \
    "SELECT COUNT(*) FROM hikari_competition_runs WHERE status IN ('scheduled','running','paused');" \
    | tr -d '[:space:]')
  if [[ "$abertas" != "0" ]]; then
    echo "ERRO: há execução agendada, em andamento ou pausada. Cancele-a em Execuções" >&2
    echo "      e rode de novo; reagende depois da troca." >&2
    exit 1
  fi
  if [[ "$(contar submissions)" != "0" ]]; then
    echo "ERRO: os desafios instalados já receberam submissões. Arquive a edição com" >&2
    echo "      archive_edition.sh --nova-edicao antes de trocar o cenário." >&2
    exit 1
  fi
}

guardar_copia_do_banco() {
  local destino="$LOCAL_DIR/artifacts/antes-de-substituir-cenario-$(date +%Y%m%d-%H%M%S).sql"
  mkdir -p "$LOCAL_DIR/artifacts"
  hikari_mariadb_dump > "$destino"
  echo "Cópia do banco antes da troca: $destino"
}

apagar_cenario_instalado() {
  hikari_mariadb -e "
    SET FOREIGN_KEY_CHECKS=0;
    START TRANSACTION;
    DELETE FROM hikari_lesson_unlocks; DELETE FROM hikari_challenge_lessons;
    DELETE FROM unlocks; DELETE FROM awards; DELETE FROM solves; DELETE FROM submissions;
    DELETE FROM hints; DELETE FROM flags; DELETE FROM tags; DELETE FROM hikari_challenges;
    DELETE FROM hikari_challenge_library_entries; DELETE FROM hikari_challenge_library_imports;
    DELETE FROM hikari_files; DELETE FROM challenges;
    COMMIT;
    SET FOREIGN_KEY_CHECKS=1;"
}

importar_pacote() {
  hikari_compose cp "$PACOTE" "ctfd:$NO_CONTEINER"
  hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd PACOTE="$NO_CONTEINER" python - <<'PY'
import os

from CTFd import create_app

app = create_app()
with app.app_context():
    from werkzeug.datastructures import FileStorage

    from CTFd.models import Users
    from CTFd.plugins.hikari_plugin.hikari_challenge_library.service import import_library

    caminho = os.environ["PACOTE"]
    administrador = Users.query.filter_by(type="admin").order_by(Users.id).first()
    with open(caminho, "rb") as arquivo:
        biblioteca = import_library(FileStorage(stream=arquivo, filename=os.path.basename(caminho)),
                                    administrador.id)
    print(f"Importado: {biblioteca.display_name}")
PY
  hikari_compose exec -T -u root ctfd rm -f "$NO_CONTEINER"
}

conferir_contagens() {
  local esperado
  esperado=$(python3 - "$PACOTE" <<'PY'
import json
import sys
import zipfile

desafios = json.loads(zipfile.ZipFile(sys.argv[1]).read("manifest.json"))["challenges"]
respostas = sum(1 + len(desafio.get("flags_alternativas", [])) for desafio in desafios)
licoes = sum(1 for desafio in desafios if desafio.get("lesson"))
print(f"{len(desafios)} {respostas} {licoes}")
PY
)
  local instalado
  instalado="$(contar challenges) $(contar flags) $(contar hikari_challenge_lessons)"
  if [[ "$instalado" != "$esperado" ]]; then
    echo "ERRO: o pacote declara desafios, respostas e lições '$esperado'," >&2
    echo "      e a instalação ficou com '$instalado'." >&2
    exit 1
  fi
  echo "Instalados: $instalado (desafios, respostas aceitas, soluções comentadas)."
}

# A ordem das categorias na tela segue o vocabulário. Aplicada a cada troca, uma
# tática nova no vocabulário não fica no fim da página por esquecimento.
aplicar_ordem_das_categorias() {
  hikari_compose cp "$SCRIPT_DIR/attack_taxonomy.py" ctfd:/tmp/attack_taxonomy.py > /dev/null
  hikari_compose exec -T -w /opt/CTFd ctfd env PYTHONPATH=/opt/CTFd python /tmp/attack_taxonomy.py \
    | grep -F "Ordem aplicada"
}

recusar_se_houver_prova
guardar_copia_do_banco
apagar_cenario_instalado
importar_pacote
conferir_contagens
aplicar_ordem_das_categorias
bash "$SCRIPT_DIR/rebuild_siem_data.sh"
echo "Impressão do cenário: $(python3 "$LOCAL_DIR/curadoria/impressao_do_pacote.py" "$PACOTE")"
echo "Cenário substituído. Agende a execução em Execuções."
