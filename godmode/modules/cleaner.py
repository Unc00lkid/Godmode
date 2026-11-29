"""CLEANER module for GODMODE."""
import os
import shutil
import subprocess

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import confirm, prompt_line, run, format_bytes
from godmode.core.platform import Platform
from godmode.core import security


class CleanerModule(BaseModule):
    name = "CLEANER"
    menu_items = [
        ("1", "Кэш pacman"),
        ("2", "Кэш пользователя"),
        ("3", "Временные файлы"),
        ("4", "Сиротские пакеты"),
        ("5", "Большие файлы"),
        ("6", "Использование диска"),
    ]

    def __init__(self, renderer):
        super().__init__(renderer)
        self.platform = Platform()

    def handle(self, choice):
        actions = {
            "1": self.pacman_cache,
            "2": self.user_cache,
            "3": self.temp_files,
            "4": self.orphan_packages,
            "5": self.large_files,
            "6": self.disk_usage,
        }
        action = actions.get(choice)
        if action:
            action()
        else:
            self.error("Неверный выбор.")

    def _size_of_path(self, path):
        total = 0
        try:
            if os.path.isfile(path):
                return os.path.getsize(path)
            for dirpath, _, filenames in os.walk(path):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    try:
                        total += os.path.getsize(fp)
                    except OSError:
                        pass
        except Exception:
            pass
        return total

    def _inspect(self, title, paths):
        self.renderer.clear()
        self.draw_header()
        lines = [title, ""]
        total = 0
        for p in paths:
            size = self._size_of_path(p)
            total += size
            marker = "[exist]" if os.path.exists(p) else "[missing]"
            lines.append(f"{marker} {format_bytes(size):<10} {p}")
        lines.append("")
        lines.append(f"Всего можно освободить: {format_bytes(total)}")
        self.put_lines(11, lines)
        self.renderer.put_centered(self.height - 1, ("0. Назад", styles.FG_LIME))
        self.renderer.flush()
        return total

    def pacman_cache(self):
        if not self.platform.is_arch():
            self.error("Кэш pacman доступен только на Arch Linux.")
            self.wait()
            return
        cache_dir = "/var/cache/pacman/pkg"
        self._inspect("Кэш pacman:", [cache_dir])
        if confirm("Очистить кэш pacman?"):
            try:
                result = subprocess.run(["sudo", "pacman", "-Sc"])
                self.error("Кэш очищен." if result.returncode == 0 else f"Ошибка {result.returncode}")
            except Exception as e:
                self.error(f"Ошибка: {e}")
            self.wait()

    def user_cache(self):
        cache_dir = os.path.expanduser("~/.cache")
        total = self._inspect("Кэш пользователя:", [cache_dir])
        self.renderer.put_centered(
            self.height - 2,
            ("ВНИМАНИЕ: удалятся ВСЕ данные приложений в ~/.cache", styles.FG_RED),
        )
        self.renderer.flush()
        if confirm(f"Очистить кэш пользователя ({format_bytes(total)})?"):
            try:
                for item in os.listdir(cache_dir):
                    path = os.path.join(cache_dir, item)
                    if os.path.islink(path):
                        os.unlink(path)
                    elif os.path.isfile(path):
                        os.remove(path)
                    elif os.path.isdir(path):
                        shutil.rmtree(path)
                self.error("Кэш пользователя очищен.")
            except Exception as e:
                self.error(f"Ошибка: {e}")
            self.wait()

    def temp_files(self):
        tmp_dirs = ["/tmp", os.path.expanduser("~/tmp")]
        self._inspect("Временные файлы:", tmp_dirs)
        if confirm("Очистить временные файлы?"):
            self.error("Временные файлы не очищены автоматически — сделай это вручную.")
            self.wait()

    def orphan_packages(self):
        if not self.platform.is_arch():
            self.error("Сиротские пакеты доступны только на Arch Linux.")
            self.wait()
            return
        res = run(["pacman", "-Qdtq"], timeout=30)
        orphans = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        # Validate orphan names before passing to pacman.
        orphans = [o for o in orphans if security.sanitize_package_name(o)]
        self.renderer.clear()
        self.draw_header()
        if not orphans:
            lines = ["Сиротских пакетов не найдено."]
        else:
            lines = ["Сиротские пакеты:", ""] + orphans[: self.height - 10]
        self.put_lines(12, lines)
        self.renderer.flush()
        if orphans and confirm("Удалить сиротские пакеты?"):
            try:
                result = subprocess.run(["sudo", "pacman", "-Rns"] + orphans)
                self.error("Удалено." if result.returncode == 0 else f"Ошибка {result.returncode}")
            except Exception as e:
                self.error(f"Ошибка: {e}")
            self.wait()
        else:
            self.wait()

    def large_files(self):
        raw_path = prompt_line("Путь для поиска [/home]: ") or os.path.expanduser("~")
        path = security.sanitize_path(raw_path)
        if not path or not os.path.exists(path):
            self.error("Некорректный или несуществующий путь.")
            self.wait()
            return
        size_str = prompt_line("Минимальный размер в МБ [100]: ") or "100"
        try:
            min_mb = int(size_str)
        except ValueError:
            self.error("Некорректный размер.")
            self.wait()
            return
        min_bytes = min_mb * 1024 * 1024
        found = []
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, (f"Поиск файлов больше {min_mb} МБ в {path}...", styles.FG_YELLOW))
        self.renderer.flush()
        try:
            for root, _, files in os.walk(path):
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        if os.path.getsize(fp) >= min_bytes:
                            found.append(fp)
                    except OSError:
                        pass
                    if len(found) >= 100:
                        break
                if len(found) >= 100:
                    break
        except Exception as e:
            self.error(f"Ошибка: {e}")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        lines = [f"Найдено файлов >= {min_mb} МБ:", ""] + found[: self.height - 10]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def disk_usage(self):
        res = run(["df", "-h"], timeout=30)
        self.renderer.clear()
        self.draw_header()
        lines = res.stdout.splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()
