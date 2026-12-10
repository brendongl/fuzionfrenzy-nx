#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CONSOLE_ENV="${CONSOLE_ENV:-$ROOT/tools/switch/credentials.env}"
while IFS='=' read -r key value; do
    case "$key" in SWITCH_IP|FTP_PORT|FTP_USER|FTP_PASS) export "$key=$value" ;; esac
done < "$CONSOLE_ENV"
SD_DIR=/switch/fuzionfrenzy
FTP_BASE="ftp://$SWITCH_IP:$FTP_PORT"
GAME="$ROOT/game/assets"
LOGS="$ROOT/out/switch/logs"

ftp_curl() { curl -sS --retry 3 --retry-delay 3 --retry-all-errors --user "$FTP_USER:$FTP_PASS" "$@"; }
ftp_put() { ftp_curl --ftp-create-dirs -T "$1" "$FTP_BASE$SD_DIR/$2"; }
remote_size() { ftp_curl --head "$FTP_BASE$SD_DIR/$1" 2>/dev/null | tr -d '\r' | awk '/^Content-Length/ {print $2}'; }

put_game() {
    (cd -L "$GAME" && find -L . -type f | sed 's#^\./##' | sort) | while IFS= read -r file; do
        if [ "$(remote_size "game/$file")" = "$(wc -c < "$GAME/$file" | tr -d " ")" ]; then
            continue
        fi
        echo "game/$file" >&2
        ftp_put "$GAME/$file" "game/$file"
    done
}

get_logs() {
    mkdir -p "$LOGS"
    ftp_curl -l "$FTP_BASE$SD_DIR/logs/" | tr -d '\r' | sed 's#.*/##' | while IFS= read -r name; do
        ftp_curl "$FTP_BASE$SD_DIR/logs/$name" -o "$LOGS/$name"
    done
}

ftp_curl --max-time 5 -l "$FTP_BASE/" > /dev/null
case "${1:?nro, game, logs or reset-settings}" in
    nro) ftp_put "$ROOT/out/switch/fuzionfrenzy.nro" fuzionfrenzy.nro ;;
    game) put_game ;;
    logs) get_logs ;;
    reset-settings) ftp_curl -Q "DELE $SD_DIR/settings.toml" "$FTP_BASE/" > /dev/null ;;
    *) echo "usage: deploy.sh nro|game|logs|reset-settings" >&2; exit 2 ;;
esac
