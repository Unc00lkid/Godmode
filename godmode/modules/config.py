"""CONFIGURATION module for GODMODE.

Quick access to user configuration files. The menu is adapted to the
platform: Hyprland/Waybar/GTK on Linux rice setups, shell and terminal
configs on macOS, PowerShell/Windows Terminal/Git on Windows.
"""
import glob
import os
import shutil
import subprocess

from godmode.modules.base import BaseModule
from godmode.core.utils import confirm, prompt_line, run
from godmode.core.platform import Platform
from godmode.core import security


# Linux rice configuration files (kept from the original GODMODE).
LINUX_PATHS = {
    "hyprland": "~/.config/hypr/hyprland.conf",
    "waybar": "~/.config/waybar/config",
    "kitty": "~/.config/kitty/kitty.conf",
    "alacritty": "~/.config/alacritty/alacritty.toml",
    "gtk3": "~/.config/gtk-3.0/settings.ini",
    "gtk4": "~/.config/gtk-4.0/settings.ini",
    "bash": "~/.bashrc",
    "zsh": "~/.zshrc",
}

MACOS_PATHS = {
    "zsh": "~/.zshrc",
    "bash": "~/.bashrc",
    "kitty": "~/.config/kitty/kitty.conf",
    "alacritty": "~/.config/alacritty/alacritty.toml",
    "git": "~/.gitconfig",
}

WINDOWS_PATHS = {
    "git": "~/.gitconfig",
    "wsl": "~/.wslconfig",
    "powershell_fallback": "~/Documents/WindowsPowerShell/Microsoft.PowerShell_profile.ps1",
}


def detect_editor():
    for var in ("VISUAL", "EDITOR"):
        val = os.environ.get(var)
        if val:
            return val
    for ed in ("nvim", "vim", "nano", "micro", "vi", "notepad"):
        if shutil.which(ed):
            return ed
    return "nano"


class ConfigModule(BaseModule):
    name = "CONFIGURATION"

    def __init__(self, renderer):
        super().__init__(renderer)
        self.platform = Platform()
        self._entries = []  # list of (label, resolver) built per platform
        self.menu_items = self._build_menu()

    # -- menu construction ---------------------------------------------------

    def _build_menu(self):
        entries = []
        if self.platform.is_windows():
            entries.append(("PowerShell профиль", self._resolve_powershell_profile))
            entries.append(("Windows Terminal", self._resolve_terminal_settings))
            entries.append(("Git (~/.gitconfig)", lambda: self._expand(WINDOWS_PATHS["git"])))
            entries.append(("WSL (~/.wslconfig)", lambda: self._expand(WINDOWS_PATHS["wsl"])))
        elif self.platform.is_macos():
            entries.append(("zsh (~/.zshrc)", lambda: self._expand(MACOS_PATHS["zsh"])))
            entries.append(("bash (~/.bashrc)", lambda: self._expand(MACOS_PATHS["bash"])))
            entries.append(("Терминал (kitty/alacritty)", self._macos_terminal))
            entries.append(("Git (~/.gitconfig)", lambda: self._expand(MACOS_PATHS["git"])))
        else:
            entries.append(("Hyprland", lambda: self._expand(LINUX_PATHS["hyprland"])))
            entries.append(("Waybar", lambda: self._expand(LINUX_PATHS["waybar"])))
            entries.append(("Терминал (kitty/alacritty)", self._linux_terminal))
            entries.append(("GTK (gtk3/gtk4)", self._linux_gtk))
            entries.append(("Оболочка (bash/zsh)", self._linux_shell))
        # Generic entries shared by every platform.
        entries.append(("Открыть произвольный файл", self.open_custom))
        entries.append(("Резервная копия файла", self.backup_file))

        self._entries = entries
        return [(str(i + 1), label) for i, (label, _) in enumerate(entries)]

    @staticmethod
    def _expand(path):
        return os.path.expanduser(path)

    def handle(self, choice):
        try:
            idx = int(choice) - 1
        except ValueError:
            idx = -1
        if 0 <= idx < len(self._entries):
            resolver = self._entries[idx][1]
            if resolver in (self.open_custom, self.backup_file):
                resolver()
            else:
                self._open_in_editor(resolver())
        else:
            self.error("Неверный выбор.")

    # -- platform resolvers -----------------------------------------------------

    def _linux_terminal(self):
        for key in ("kitty", "alacritty"):
            path = self._expand(LINUX_PATHS[key])
            if os.path.exists(path):
                return path
        return None

    def _linux_gtk(self):
        for key in ("gtk3", "gtk4"):
            path = self._expand(LINUX_PATHS[key])
            if os.path.exists(path):
                return path
        return None

    def _linux_shell(self):
        for key in ("zsh", "bash"):
            path = self._expand(LINUX_PATHS[key])
            if os.path.exists(path):
                return path
        return None

    def _macos_terminal(self):
        for key in ("kitty", "alacritty"):
            path = self._expand(MACOS_PATHS[key])
            if os.path.exists(path):
                return path
        return None

    def _resolve_powershell_profile(self):
        res = run(["powershell", "-NoProfile", "-Command", "$PROFILE"], timeout=15)
        path = (res.stdout or "").strip().splitlines()[0] if res.stdout else ""
        if path and os.path.exists(os.path.dirname(path)):
            return path
        return self._expand(WINDOWS_PATHS["powershell_fallback"])

    def _resolve_terminal_settings(self):
        local = os.environ.get("LOCALAPPDATA", "")
        pattern = os.path.join(local, "Packages", "Microsoft.WindowsTerminal*", "LocalState", "settings.json")
        matches = glob.glob(pattern)
        return matches[0] if matches else None

    # -- common actions -----------------------------------------------------------

    def _open_in_editor(self, path):
        editor = detect_editor()
        editor_args = security.split_editor(editor)
        if not editor_args:
            self.error(f"Не удалось разобрать редактор: {editor}")
            self.wait()
            return
        if not path or not os.path.exists(path):
            self.error(f"Файл не найден: {path}")
            self.wait()
            return
        if confirm(f"Открыть {path} в {editor}?"):
            try:
                subprocess.run(editor_args + [path])
            except Exception as e:
                self.error(f"Ошибка: {e}")
                self.wait()

    def open_custom(self):
        path = prompt_line("Путь к файлу: ")
        path = security.sanitize_path(path)
        if not path:
            self.error("Некорректный путь.")
            self.wait()
            return
        self._open_in_editor(path)

    def backup_file(self):
        path = prompt_line("Путь к файлу для резервной копии: ")
        path = security.sanitize_path(path)
        if not path:
            self.error("Некорректный путь.")
            self.wait()
            return
        if not os.path.exists(path):
            self.error("Файл не найден.")
            self.wait()
            return
        backup_path = path + ".godmode.bak"
        if os.path.exists(backup_path):
            if not confirm("Резервная копия уже существует. Перезаписать?"):
                return
        try:
            shutil.copy2(path, backup_path)
            self.error(f"Резервная копия сохранена: {backup_path}")
        except Exception as e:
            self.error(f"Ошибка: {e}")
        self.wait()
