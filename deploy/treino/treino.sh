#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Instância de treino do minicurso, isolada da instância da competição.
#
# Uso:  bash deploy/treino/treino.sh subir <fim-em-UTC, ex. 2026-10-15T14:30>
#       bash deploy/treino/treino.sh conferir
#       bash deploy/treino/treino.sh atualizar     (recria a plataforma, mantém contas)
#       bash deploy/treino/treino.sh descer
#       bash deploy/treino/treino.sh publicar      (Nginx e certificado; exige o DNS)
#       bash deploy/treino/treino.sh despublicar
#
# Os scripts de deploy/local adotam por conta própria a stack que estiver
# rodando e o arquivo de ambiente da produção, e apontam para a porta 8000 por
# padrão. No servidor da prova, qualquer um desses padrões cai sobre a
# competição. Este script fixa projeto, arquivos, porta e endereço antes de
# chamá-los e confere, antes de cada passo, que o alvo é a instância de treino.

set -euo pipefail

PASTA=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL=$(cd "$PASTA/../local" && pwd)
PROJETO=hikaritreino
PROJETO_DA_PROVA=hikari
source "$LOCAL/lib/modelos.sh"
PORTA=${HIKARI_TREINO_PORTA:-8100}
DOMINIO_DA_PROVA=$(dominio_da_prova)
DOMINIO=${HIKARI_TREINO_DOMINIO:-treino.$DOMINIO_DA_PROVA}
NOME_DO_TREINO=${HIKARI_TREINO_NOME:-Treino Hikari}
# Os pacotes de desafios do treino são da instalação: ficam numa pasta que o
# operador escolhe, fora do repositório.
CENARIOS=${HIKARI_TREINO_CENARIOS:-$PASTA/cenarios}
PACOTE="$CENARIOS/minicurso-aurora.zip"
# A Ponte para a Arena treina os mesmos gestos no formato de registro da competição.
PACOTE_DA_PONTE="$CENARIOS/minicurso-ponte.zip"
CREDENCIAIS="$PASTA/.credenciais"
AMBIENTE="$PASTA/.treino.env"

# Senha do administrador e chave das sessões são geradas uma vez e ficam só
# neste servidor, fora do repositório.
if [[ ! -s "$CREDENCIAIS" ]]; then
  ( umask 077
    printf 'ADMIN_PASSWORD=%s\nSECRET_KEY=%s\n' \
      "$(openssl rand -base64 18 | tr -d '/+=')" "$(openssl rand -hex 32)" > "$CREDENCIAIS" )
fi
source "$CREDENCIAIS"
export ADMIN_PASSWORD SECRET_KEY
# O login com Google é o mesmo cliente OAuth da prova, para a entrada no treino
# ser igual à da competição; só o endereço de retorno muda.
AMBIENTE_DA_PROVA="$PASTA/../production/.compose.env"
( umask 077
  printf 'COMPOSE_PROJECT_NAME=%s\nCTFD_PORT=%s\nHIKARI_DOMAIN=%s\nSECRET_KEY=%s\nHIKARI_OAUTH_REDIRECT_BASE=https://%s\n' \
    "$PROJETO" "$PORTA" "$DOMINIO" "$SECRET_KEY" "$DOMINIO" > "$AMBIENTE"
  if [[ -r "$AMBIENTE_DA_PROVA" ]]; then
    grep -E '^HIKARI_GOOGLE_CLIENT_(ID|SECRET)=' "$AMBIENTE_DA_PROVA" >> "$AMBIENTE" || true
  fi )
export COMPOSE_PROJECT_NAME=$PROJETO
export COMPOSE_FILE="$LOCAL/docker-compose.yml:$PASTA/docker-compose.treino.yml"
export HIKARI_COMPOSE_ENV_FILE=$AMBIENTE
export CTFD_PORT=$PORTA HIKARI_DOMAIN=$DOMINIO
export CTFD_URL="http://127.0.0.1:$PORTA"
export HIKARI_ACCEPTANCE_CONTEXT=1
source "$LOCAL/lib/compose.sh"

garantir_isolamento() {
  [[ "$COMPOSE_PROJECT_NAME" == "$PROJETO" ]] \
    || { echo "RECUSADO: o projeto resolveu para '$COMPOSE_PROJECT_NAME', não '$PROJETO'." >&2; exit 3; }
  [[ "$CTFD_URL" == "http://127.0.0.1:$PORTA" && "$PORTA" != "8000" ]] \
    || { echo "RECUSADO: o endereço '$CTFD_URL' não é o da instância de treino." >&2; exit 3; }
  local alvo
  alvo=$(hikari_compose ps -q ctfd 2>/dev/null | head -1)
  if [[ -n "$alvo" ]]; then
    local projeto_do_alvo
    projeto_do_alvo=$(docker inspect "$alvo" --format '{{index .Config.Labels "com.docker.compose.project"}}')
    [[ "$projeto_do_alvo" == "$PROJETO" ]] \
      || { echo "RECUSADO: o contêiner alvo pertence a '$projeto_do_alvo'." >&2; exit 3; }
  fi
}

esperar_plataforma() {
  until curl -s -o /dev/null -w '%{http_code}' "$CTFD_URL/" | grep -qE '200|302'; do
    if [[ -z "$(hikari_compose ps -q --status running ctfd)" ]]; then
      hikari_compose logs --tail 20 ctfd >&2
      echo "O CTFd da instância de treino parou." >&2
      exit 1
    fi
    sleep 3
  done
  until hikari_compose exec -T kibana curl -s localhost:5601/hikari/kibana/api/status 2>/dev/null \
      | grep -q '"level":"available"'; do
    sleep 5
  done
}

subir() {
  local fim=$1
  garantir_isolamento
  [[ ! -e "$SITE_DO_TREINO" ]] \
    || { echo "RECUSADO: o treino está publicado; rode 'descer' antes de subir de novo." >&2; exit 3; }
  hikari_compose up -d --build
  esperar_plataforma
  garantir_isolamento
  export CTF_NAME="$NOME_DO_TREINO" USER_MODE=teams ADMIN_EMAIL="admin@$DOMINIO"
  for passo in setup_ctfd ensure_admin apply_theme apply_branding configure_siem import_siem_dashboards; do
    garantir_isolamento
    bash "$LOCAL/scripts/$passo.sh" | tail -1
  done
  garantir_isolamento
  bash "$LOCAL/scripts/substituir_cenario.sh" "$PACOTE" | tail -2
  garantir_isolamento
  hikari_compose cp "$PACOTE_DA_PONTE" ctfd:/tmp/minicurso-ponte.zip
  hikari_compose cp "$PASTA/importar_pacote.py" ctfd:/tmp/importar_pacote.py
  hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python /tmp/importar_pacote.py /tmp/minicurso-ponte.zip \
    2>/dev/null | grep '^IMPORTADO'
  garantir_isolamento
  hikari_compose cp "$PASTA/preparar_turma.py" ctfd:/tmp/preparar_turma.py
  hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python /tmp/preparar_turma.py --fim "$fim" \
    2>/dev/null | grep -E '^(CADASTRO|EXECUCAO)'
  copiar_administradores
  # Só volta ao endereço público depois de configurada: antes disso a plataforma
  # mostra o assistente de instalação, e quem o completasse viraria administrador.
  if [[ -s /etc/letsencrypt/live/$DOMINIO/fullchain.pem ]]; then
    publicar
  fi
}

conferir() {
  garantir_isolamento
  echo "treino: $(curl -s -o /dev/null -w '%{http_code}' "$CTFD_URL/login") em $CTFD_URL"
  hikari_compose exec -T elasticsearch curl -s "localhost:9200/competition1/_count"; echo
  docker stats --no-stream --format '{{.Name}}\t{{.MemUsage}}' | grep "^$PROJETO-" || true
  echo "prova: $(docker ps --filter "label=com.docker.compose.project=$PROJETO_DA_PROVA" -q | wc -l | tr -d ' ') contêineres de pé"
}

descer() {
  garantir_isolamento
  # O endereço sai do ar antes da instância, para nunca apontar para uma vazia.
  if [[ -e "$SITE_DO_TREINO" ]]; then
    despublicar
  fi
  hikari_compose down -v --rmi local --remove-orphans
  echo "Instância de treino removida; a da prova segue com" \
    "$(docker ps --filter "label=com.docker.compose.project=$PROJETO_DA_PROVA" -q | wc -l | tr -d ' ') contêineres."
}

SITE_DO_TREINO=/etc/nginx/sites-enabled/treino

# Cada recarga do Nginx passa antes por nginx -t: uma configuração inválida é
# recusada sem afetar o site da competição, que vive em outro arquivo.
recarregar_nginx() {
  sudo nginx -t
  sudo systemctl reload nginx
}

publicar() {
  if [[ ! -s /etc/letsencrypt/live/$DOMINIO/fullchain.pem ]]; then
    sudo mkdir -p /var/www/certbot
    preencher_modelo "$PASTA/nginx-treino-http.conf" DOMINIO | sudo tee "$SITE_DO_TREINO" >/dev/null
    recarregar_nginx
    sudo certbot certonly --webroot -w /var/www/certbot -d "$DOMINIO" --non-interactive --agree-tos \
      --register-unsafely-without-email
  fi
  preencher_modelo "$PASTA/nginx-treino.conf" DOMINIO PORTA | sudo tee "$SITE_DO_TREINO" >/dev/null
  recarregar_nginx
  echo "publicado: https://$DOMINIO -> $(curl -s -o /dev/null -w '%{http_code}' "https://$DOMINIO/login")"
}

# Os administradores da prova também administram o treino, com a mesma senha.
# Da prova só se lê: um SELECT no banco dela, nada é gravado lá.
copiar_administradores() {
  local banco_da_prova="$PROJETO_DA_PROVA-db-1" lista
  if ! docker inspect "$banco_da_prova" > /dev/null 2>&1; then
    echo "ADMINISTRADORES: a prova não roda nesta máquina; nenhum copiado"
    return 0
  fi
  lista=$(mktemp)
  docker exec "$banco_da_prova" sh -c 'mariadb -u"$MARIADB_USER" -p"$MARIADB_PASSWORD" "$MARIADB_DATABASE" -N -B -r \
    -e "SELECT name, email, password FROM users WHERE type = '"'"'admin'"'"' AND email IS NOT NULL"' > "$lista"
  garantir_isolamento
  hikari_compose cp "$PASTA/importar_administradores.py" ctfd:/tmp/importar_administradores.py
  hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python /tmp/importar_administradores.py < "$lista" \
    2>/dev/null | grep '^ADMINISTRADORES'
  rm -f "$lista"
}

# Aplica o ambiente e os limites atuais aos contêineres e reabre o cadastro;
# contas, progresso e índice ficam como estão.
atualizar() {
  garantir_isolamento
  hikari_compose up -d --build
  esperar_plataforma
  garantir_isolamento
  hikari_compose cp "$PASTA/preparar_turma.py" ctfd:/tmp/preparar_turma.py
  hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python /tmp/preparar_turma.py --apenas-cadastro \
    2>/dev/null | grep '^CADASTRO'
  copiar_administradores
}

despublicar() {
  sudo rm -f "$SITE_DO_TREINO"
  recarregar_nginx
  echo "https://$DOMINIO fora do ar; https://$DOMINIO_DA_PROVA -> $(curl -s -o /dev/null -w '%{http_code}' "https://$DOMINIO_DA_PROVA/")"
}

case "${1:-}" in
  subir) subir "${2:?informe o fim em UTC}" ;;
  conferir) conferir ;;
  descer) descer ;;
  publicar) publicar ;;
  atualizar) atualizar ;;
  despublicar) despublicar ;;
  *) echo "uso: $0 subir <fim-UTC> | conferir | atualizar | descer | publicar | despublicar" >&2; exit 2 ;;
esac
