#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
# Publica www.hikari.seg.br como redirecionamento para https://hikari.seg.br,
# com certificado próprio. Exige o DNS de www apontando para este servidor.
#
# Uso:  sudo bash deploy/production/publicar_www.sh

set -euo pipefail

PASTA=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
DOMINIO=www.hikari.seg.br
SITE=/etc/nginx/sites-enabled/hikari-www

recarregar_nginx() {
  nginx -t
  systemctl reload nginx
}

if [[ ! -s /etc/letsencrypt/live/$DOMINIO/fullchain.pem ]]; then
  mkdir -p /var/www/certbot
  cp "$PASTA/nginx-www-http.conf" "$SITE"
  recarregar_nginx
  certbot certonly --webroot -w /var/www/certbot -d "$DOMINIO" --non-interactive --agree-tos \
    --register-unsafely-without-email
fi
cp "$PASTA/nginx-www.conf" "$SITE"
recarregar_nginx
echo "publicado: https://$DOMINIO -> $(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "https://$DOMINIO/")"
