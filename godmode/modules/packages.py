"""PACKAGES module for GODMODE."""
import shutil

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import confirm, prompt_line, run
from godmode.core.platform import Platform
from godmode.core import security


class PackagesModule(BaseModule):
    name = "PACKAGES"
    menu_items = [
        ("1", "Обновить систему"),
        ("2", "Найти пакет"),
        ("3", "Установить пакет"),
        ("4", "Удалить пакет"),
        ("5", "Список установленных"),
        ("6", "Сиротские пакеты"),
        ("7", "Кэш pacman"),
        ("8", "AUR через yay"),
    ]

    def __init__(self, renderer):
        super().__init__(renderer)
        self.platform = Platform()
        self.yay_available = shutil.which("yay") is not None
        self.pm = self.platform.package_manager()
        self.arch_supported = self.platform.is_arch()

    def _check_supported(self):
        if not self.arch_supported:
            self.renderer.clear()
            self.draw_header()
            self.renderer.put_centered(12, ("Управление пакетами поддерживается только на Arch Linux.", styles.FG_RED))
            self.renderer.put_centered(14, (f"Обнаружена платформа: {self.platform}", styles.FG_YELLOW))
            self.renderer.flush()
            self.wait()
            return False
        return True

    def handle(self, choice):
        if not self._check_supported():
            return
        actions = {
            "1": self.update_system,
            "2": self.search_package,
            "3": self.install_package,
            "4": self.remove_package,
            "5": self.list_installed,
            "6": self.list_orphans,
            "7": self.cache_menu,
            "8": self.aur_menu,
        }
        action = actions.get(choice)
        if action:
            action()
        else:
            self.error("Неверный выбор.")

    def _pacman_cmd(self, *args):
        return ["pacman"] + list(args)

    def _run_pacman(self, cmd):
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, (f"Выполняется: sudo {' '.join(cmd)}", styles.FG_YELLOW))
        self.renderer.flush()
        if confirm("Подтвердить выполнение команды"):
            # Inherit terminal so sudo password prompt works.
            import subprocess
            try:
                result = subprocess.run(["sudo"] + cmd)
                result = subprocess.CompletedProcess(cmd, result.returncode, "", "")
            except Exception as e:
                result = subprocess.CompletedProcess(cmd, 1, "", str(e))
            self._show_result(result)
        else:
            self.error("Отменено.")
            self.wait()

    def _show_result(self, result):
        self.renderer.clear()
        self.draw_header()
        lines = (result.stdout + "\n" + result.stderr).splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        status = "OK" if result.returncode == 0 else f"Ошибка {result.returncode}"
        self.renderer.put_centered(self.height - 2, (status, styles.FG_LIME))
        self.renderer.flush()
        self.wait()

    def update_system(self):
        self._run_pacman(self._pacman_cmd("-Syu"))

    def search_package(self):
        term = prompt_line("Имя пакета для поиска: ")
        term = security.sanitize_package_name(term)
        if not term:
            self.error("Некорректное имя пакета.")
            self.wait()
            return
        res = run(["pacman", "-Ss", term], timeout=30)
        self._show_result(res)

    def install_package(self):
        pkg = prompt_line("Имя пакета для установки: ")
        pkg = security.sanitize_package_name(pkg)
        if not pkg:
            self.error("Некорректное имя пакета.")
            self.wait()
            return
        self._run_pacman(self._pacman_cmd("-S", pkg))

    def remove_package(self):
        pkg = prompt_line("Имя пакета для удаления: ")
        pkg = security.sanitize_package_name(pkg)
        if not pkg:
            self.error("Некорректное имя пакета.")
            self.wait()
            return
        self._run_pacman(self._pacman_cmd("-R", pkg))

    def list_installed(self):
        res = run(["pacman", "-Q"], timeout=30)
        self._show_result(res)

    def list_orphans(self):
        res = run(["pacman", "-Qdt"], timeout=30)
        self._show_result(res)

    def cache_menu(self):
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, ("1. Просмотр кэша    2. Очистка кэша", styles.FG_BRIGHT))
        self.renderer.put_centered(14, ("0. Назад", styles.FG_LIME))
        self.renderer.flush()
        self.renderer.bottom_prompt("Выбор: ")
        self.renderer.finalize()
        try:
            sub = input("").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if sub == "1":
            res = run(["pacman", "-Sc", "--print"], timeout=30)
            self._show_result(res)
        elif sub == "2":
            if confirm("Очистить кэш pacman?"):
                import subprocess
                try:
                    result = subprocess.run(["sudo", "pacman", "-Sc"])
                    result = subprocess.CompletedProcess(["pacman", "-Sc"], result.returncode, "", "")
                except Exception as e:
                    result = subprocess.CompletedProcess(["pacman", "-Sc"], 1, "", str(e))
                self._show_result(result)
            else:
                self.error("Отменено.")
                self.wait()

    def aur_menu(self):
        self.renderer.clear()
        self.draw_header()
        if not self.yay_available:
            self.renderer.put_centered(12, ("yay не установлен. AUR недоступен.", styles.FG_RED))
            self.renderer.flush()
            self.wait()
            return
        self.renderer.put_centered(12, ("1. Установить из AUR    2. Обновить AUR", styles.FG_BRIGHT))
        self.renderer.put_centered(14, ("0. Назад", styles.FG_LIME))
        self.renderer.flush()
        self.renderer.bottom_prompt("Выбор: ")
        self.renderer.finalize()
        try:
            sub = input("").strip()
        except (EOFError, KeyboardInterrupt):
            return
        import subprocess
        if sub == "1":
            pkg = prompt_line("Имя пакета AUR: ")
            pkg = security.sanitize_package_name(pkg)
            if pkg and confirm(f"Установить {pkg} через yay?"):
                try:
                    result = subprocess.run(["yay", "-S", pkg])
                    result = subprocess.CompletedProcess(["yay", "-S", pkg], result.returncode, "", "")
                except Exception as e:
                    result = subprocess.CompletedProcess(["yay", "-S", pkg], 1, "", str(e))
                self._show_result(result)
        elif sub == "2":
            if confirm("Обновить AUR пакеты через yay?"):
                try:
                    result = subprocess.run(["yay", "-Sua"])
                    result = subprocess.CompletedProcess(["yay", "-Sua"], result.returncode, "", "")
                except Exception as e:
                    result = subprocess.CompletedProcess(["yay", "-Sua"], 1, "", str(e))
                self._show_result(result)
