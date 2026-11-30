#!/bin/bash
# Launcher for GODMODE (used when running directly from project dir)
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "Virtual environment not found. Run ./install.sh first."
    exit 1
fi

source "$VENV_DIR/bin/activate"
exec python3 "$PROJECT_DIR/godmode/main.py" "$@"
