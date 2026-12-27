#!/usr/bin/env bash
set -euo pipefail

if [[ "$OSTYPE" == linux* && "$EUID" != 0 && -z "${DOCKER_HOST:-}" && -z "${DOCKER_CONTEXT:-}" &&
      -S /var/run/docker.sock && ! -w /var/run/docker.sock ]] && [[ "$(docker context show)" == default ]]; then
    exec sudo bash "${BASH_SOURCE[0]}" "$@"
fi

cd "$(dirname "${BASH_SOURCE[0]}")"
docker compose up -d --build --wait
echo "FastAPI Template écoute sur le port 8000 sur localhost."
