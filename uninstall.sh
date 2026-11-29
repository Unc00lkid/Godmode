#!/bin/bash
set -e

# GODMODE uninstaller — removes only files created by install.sh.

INSTALL_DIR="${INSTALL_DIR:-$HOME/.local/share/godmode}"
BIN_DIR="$HOME/.local/bin"
LAUNCHER="$BIN_DIR/godmode"

remove_path_entry() {
    local file="$1"
    local marker="# Added by GODMODE installer"
    if [ -f "$file" ]; then
        if grep -qF "$marker" "$file" 2>/dev/null; then
            # Remove the marker line and the following export line.
            grep -vF "$marker" "$file" | grep -vF "export PATH=\"$BIN_DIR:\$PATH\"" > "$file.tmp" || true
            mv "$file.tmp" "$file"
            echo "Removed PATH entry from $file"
        fi
    fi
}

remove_path_fish() {
    local file="$HOME/.config/fish/config.fish"
    local marker="# Added by GODMODE installer"
    if [ -f "$file" ] && grep -qF "$marker" "$file" 2>/dev/null; then
        grep -vF "$marker" "$file" | grep -vF "fish_add_path \"$BIN_DIR\"" > "$file.tmp" || true
        mv "$file.tmp" "$file"
        echo "Removed PATH entry from $file"
    fi
}

echo "Удаление GODMODE..."

if [ -d "$INSTALL_DIR" ]; then
    rm -rf "$INSTALL_DIR"
    echo "Удалён каталог: $INSTALL_DIR"
fi

if [ -f "$LAUNCHER" ]; then
    rm -f "$LAUNCHER"
    echo "Удалён запускатель: $LAUNCHER"
fi

remove_path_entry "$HOME/.bashrc"
remove_path_entry "$HOME/.zshrc"
remove_path_fish

echo ""
echo "GODMODE удалён. Перезапусти терминал для применения изменений PATH."
