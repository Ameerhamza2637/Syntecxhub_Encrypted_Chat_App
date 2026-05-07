#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${PROJECT_DIR}/.venv"

usage() {
  echo "Usage:"
  echo "  ./run.sh setup"
  echo "  ./run.sh server [host] [port]"
  echo "  ./run.sh client [host] [port]"
  echo
  echo "Environment:"
  echo "  CHAT_KEY must be set for server/client commands."
  echo "  Example: CHAT_KEY='my-secret' ./run.sh server"
}

ensure_venv() {
  if [[ ! -d "${VENV_DIR}" ]]; then
    echo "Virtual environment not found. Run: ./run.sh setup"
    exit 1
  fi

  # shellcheck disable=SC1091
  source "${VENV_DIR}/bin/activate"
}

cmd="${1:-}"
host="${2:-127.0.0.1}"
port="${3:-9000}"

case "${cmd}" in
  setup)
    cd "${PROJECT_DIR}"
    python3 -m venv .venv
    # shellcheck disable=SC1091
    source "${VENV_DIR}/bin/activate"
    python3 -m pip install --upgrade pip
    python3 -m pip install -r requirements.txt
    echo "Setup complete. Run server/client with CHAT_KEY set."
    ;;

  server)
    if [[ -z "${CHAT_KEY:-}" ]]; then
      echo "CHAT_KEY is not set."
      echo "Example: CHAT_KEY='my-secret' ./run.sh server"
      exit 1
    fi
    ensure_venv
    cd "${PROJECT_DIR}"
    HOST="${host}" PORT="${port}" CHAT_KEY="${CHAT_KEY}" python3 server.py
    ;;

  client)
    if [[ -z "${CHAT_KEY:-}" ]]; then
      echo "CHAT_KEY is not set."
      echo "Example: CHAT_KEY='my-secret' ./run.sh client"
      exit 1
    fi
    ensure_venv
    cd "${PROJECT_DIR}"
    HOST="${host}" PORT="${port}" CHAT_KEY="${CHAT_KEY}" python3 client.py
    ;;

  *)
    usage
    exit 1
    ;;
esac
