#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Publica www.<domínio da prova> como redirecionamento para o domínio da prova,
# com certificado próprio. Exige o DNS de www apontando para este servidor.
#
# Uso:  sudo bash deploy/production/publicar_www.sh

set -euo pipefail

PASTA=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$PASTA/../local/lib/modelos.sh"
DOMINIO=$(dominio_da_prova)
WWW=www.$DOMINIO
SITE=/etc/nginx/sites-enabled/hikari-www

recarregar_nginx() {
  nginx -t
  systemctl reload nginx
}

if [[ ! -s /etc/letsencrypt/live/$WWW/fullchain.pem ]]; then
  mkdir -p /var/www/certbot
  preencher_modelo "$PASTA/nginx-www-http.conf" DOMINIO > "$SITE"
  recarregar_nginx
  certbot certonly --webroot -w /var/www/certbot -d "$WWW" --non-interactive --agree-tos \
    --register-unsafely-without-email
fi
preencher_modelo "$PASTA/nginx-www.conf" DOMINIO > "$SITE"
recarregar_nginx
echo "publicado: https://$WWW -> $(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "https://$WWW/")"
