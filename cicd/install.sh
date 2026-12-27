#!/usr/bin/env bash
set -euo pipefail

if (( EUID != 0 )); then
    exec sudo bash "$0" "$@"
fi

source /etc/os-release
case "$ID" in
    debian|ubuntu) ;;
    *) echo "Ce script nécessite Debian ou Ubuntu avec systemd." >&2; exit 1 ;;
esac

compose_ready() {
    docker compose up --help 2>/dev/null | grep -w -- '--wait' >/dev/null
}

docker_packages=(docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin)

docker_packages_available() {
    local package
    for package in "${docker_packages[@]}"; do
        LC_ALL=C apt-cache policy "$package" | grep -E 'Candidate: [0-9]' >/dev/null || return 1
    done
}

export DEBIAN_FRONTEND=noninteractive
apt-get update

if ! command -v dockerd >/dev/null || ! compose_ready || ! docker buildx version >/dev/null 2>&1; then
    if dpkg-query -W -f='${db:Status-Status}' docker.io 2>/dev/null | grep -qx installed; then
        compose=docker-compose
        if [[ "$ID" == ubuntu ]]; then
            compose=docker-compose-v2
        fi
        apt-get install -y --no-remove docker-buildx "$compose"
    else
        if ! docker_packages_available; then
            apt-get install -y ca-certificates curl
            repo="https://download.docker.com/linux/$ID"
            install -d -m 0755 /etc/apt/keyrings
            curl -fsSL "$repo/gpg" -o /etc/apt/keyrings/docker.asc
            chmod a+r /etc/apt/keyrings/docker.asc
            cat > /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: $repo
Suites: ${VERSION_CODENAME}
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
            apt-get update
            if ! docker_packages_available; then
                echo "Paquets Docker indisponibles pour $ID $VERSION_CODENAME ($(dpkg --print-architecture)). Vérifiez les messages d'apt-get update pour $repo." >&2
                apt-cache policy "${docker_packages[@]}" >&2
                exit 1
            fi
        fi
        apt-get install -y --no-remove "${docker_packages[@]}"
    fi
fi

systemctl enable --now docker
docker info >/dev/null
docker buildx version
docker compose version
if ! compose_ready; then
    echo "La version de Docker Compose doit prendre en charge up --wait." >&2
    exit 1
fi
if [[ -n "${SUDO_USER:-}" && "$SUDO_USER" != root ]]; then
    if ! id -nG "$SUDO_USER" | grep -qw docker; then
        usermod -aG docker "$SUDO_USER"
        echo "$SUDO_USER ajouté au groupe docker, qui donne des privilèges équivalents à root."
    fi
    echo "Si votre session ne connaît pas encore le groupe docker, reconnectez-vous ou lancez newgrp docker."
fi
echo "Serveur prêt. Depuis la racine du dépôt, lancez bash cicd/start.sh."
