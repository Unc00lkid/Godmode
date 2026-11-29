"""CONFIGURATION module for GODMODE."""
import os
import shutil
import subprocess

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import confirm, prompt_line, run
from godmode.core import security


CONFIG_PATHS = {
    "hyprland": "~/.config/hypr/hyprland.conf",
    "waybar": "~/.config/waybar/config",
    "kitty": "~/.config/kitty/kitty.conf",
    "alacritty": "~/.config/alacritty/alacritty.toml",
    "gtk3": "~/.config/gtk-3.0/settings.ini",
    "gtk4": "~/.config/gtk-4.0/settings.ini",
    "bash": "~/.bashrc",
    "zsh": "~/.zshrc",
}


def detect_editor():
    for var in ("VISUAL", "EDITOR"):
        val = os.environ.get(var)
        if val:
            return val
    for ed in ("nvim", "vim", "nano", "micro", "vi"):
        if shutil.which(ed):
            return ed
    return "nano"


class ConfigModule(BaseModule):
    name = "CONFIGURATION"
    menu_items = [
        ("1", "Hyprland"),
        ("2", "Waybar"),
        ("3", "Терминал"),
        ("4", "GTK"),
        ("5", "Оболочка (bash/zsh)"),
        ("6", "Открыть произвольный файл"),
        ("7", "Резервная копия файла"),
    ]

    def handle(self, choice):
        actions = {
            "1": lambda: self.open_config("hyprland"),
            "2": lambda: self.open_config("waybar"),
            "3": self.open_terminal_config,
            "4": self.open_gtk_config,
            "5": self.open_shell_config,
            "6": self.open_custom,
            "7": self.backup_file,
        }
        action = actions.get(choice)
        if action:
            action()
        else:
            self.error("Неверный выбор.")

    def _resolve(self, key):
        path = CONFIG_PATHS.get(key)
        if path:
            return os.path.expanduser(path)
        return None

    def _exists(self, path):
        return path and os.path.exists(path)

    def _open_in_editor(self, path):
        editor = detect_editor()
        editor_args = security.split_editor(editor)
        if not editor_args:
            self.error(f"Не удалось разобрать редактор: {editor}")
            self.wait()
            return
        if not self._exists(path):
            self.error(f"Файл не найден: {path}")
            self.wait()
            return
        if confirm(f"Открыть {path} в {editor}?"):
            try:
                subprocess.run(editor_args + [path])
            except Exception as e:
                self.error(f"Ошибка: {e}")
                self.wait()

    def open_config(self, key):
        path = self._resolve(key)
        self._open_in_editor(path)

    def open_terminal_config(self):
        for key in ("kitty", "alacritty"):
            path = self._resolve(key)
            if self._exists(path):
                self._open_in_editor(path)
                return
        self.error("Конфиг терминала не найден.")
        self.wait()

    def open_gtk_config(self):
        for key in ("gtk3", "gtk4"):
            path = self._resolve(key)
            if self._exists(path):
                self._open_in_editor(path)
                return
        self.error("Конфиг GTK не найден.")
        self.wait()

    def open_shell_config(self):
        for key in ("zsh", "bash"):
            path = self._resolve(key)
            if self._exists(path):
                self._open_in_editor(path)
                return
        self.error("Конфиг оболочки не найден.")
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
