#!/usr/bin/env sh
set -eu

: "${PORT:=8000}"
envsubst '$PORT' < /app/deploy/nginx.conf.template > /etc/nginx/nginx.conf

exec /usr/bin/supervisord -n -c /etc/supervisor/conf.d/supervisord.conf
