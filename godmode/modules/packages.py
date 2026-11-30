"""PACKAGES module for GODMODE.

Adaptive package management: pacman (Arch + AUR via yay), apt
(Debian/Ubuntu), dnf/yum (Fedora/RHEL), zypper (openSUSE), winget
(Windows) and brew (macOS). The menu is built from what is actually
available on the running system.
"""
import shutil

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import confirm, prompt_line, run, elevate, run_interactive
from godmode.core.platform import Platform
from godmode.core import security


# Package managers whose install/remove/update actions need elevation.
_NEEDS_SUDO = ("pacman", "apt", "dnf", "yum", "zypper")


class PackagesModule(BaseModule):
    name = "PACKAGES"

    def __init__(self, renderer):
        super().__init__(renderer)
        self.platform = Platform()
        self.yay_available = shutil.which("yay") is not None
        self.pm = self.platform.package_manager()
        self.menu_items = self._build_menu()

    # -- menu construction ---------------------------------------------------

    def _build_menu(self):
        base = [
            ("1", "Обновить систему"),
            ("2", "Найти пакет"),
            ("3", "Установить пакет"),
            ("4", "Удалить пакет"),
            ("5", "Список установленных"),
        ]
        if self.pm == "pacman":
            base += [
                ("6", "Сиротские пакеты"),
                ("7", "Кэш pacman"),
            ]
            # AUR is offered only when an Arch-compatible package manager
            # is detected AND yay is actually installed.
            if self.yay_available:
                base += [("8", "AUR через yay")]
        elif self.pm == "apt":
            base += [
                ("6", "Неиспользуемые пакеты (autoremove)"),
                ("7", "Кэш apt"),
            ]
        elif self.pm in ("dnf", "yum"):
            base += [
                ("6", "Неиспользуемые пакеты (autoremove)"),
                ("7", "Кэш dnf"),
            ]
        elif self.pm == "zypper":
            base += [
                ("6", "Пакеты-сироты (обзор)"),
                ("7", "Кэш zypper"),
            ]
        elif self.pm == "brew":
            base += [
                ("6", "Неиспользуемые пакеты (autoremove)"),
                ("7", "Кэш brew (cleanup)"),
            ]
        return base

    def _check_supported(self):
        if not self.pm:
            self.renderer.clear()
            self.draw_header()
            self.renderer.put_centered(12, ("Пакетный менеджер не обнаружен на этой платформе.", styles.FG_RED))
            self.renderer.put_centered(14, (f"Обнаружена платформа: {self.platform.pretty()}", styles.FG_YELLOW))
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
            "6": self._autoremove(),
            "7": self._cache_action(),
            "8": self.aur_menu,
        }
        action = actions.get(choice)
        if action and (choice != "8" or self.pm == "pacman"):
            action()
        else:
            self.error("Неверный выбор.")

    # -- generic helpers ---------------------------------------------------

    def _autoremove(self):
        if self.pm == "pacman":
            return self.list_orphans
        return self._pkg_autoremove

    def _cache_action(self):
        if self.pm == "pacman":
            return self.cache_menu
        return self._pkg_cache

    def _run_elevated(self, cmd):
        """Run a package command, with sudo on Unix platforms, after confirmation."""
        full = elevate(cmd) if self.pm in _NEEDS_SUDO else list(cmd)
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, (f"Выполняется: {' '.join(full)}", styles.FG_YELLOW))
        self.renderer.flush()
        if confirm("Подтвердить выполнение команды"):
            # Inherit terminal so sudo password prompt works.
            result = run_interactive(full)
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

    # -- common actions ------------------------------------------------------

    def update_system(self):
        if self.pm == "apt":
            self._run_elevated(["apt", "update"])
            self._run_elevated(["apt", "upgrade"])
        elif self.pm == "zypper":
            self._run_elevated(["zypper", "refresh"])
            self._run_elevated(["zypper", "update"])
        elif self.pm == "pacman":
            self._run_elevated(["pacman", "-Syu"])
        elif self.pm in ("dnf", "yum"):
            self._run_elevated([self.pm, "upgrade"])
        elif self.pm == "winget":
            self._run_elevated(["winget", "upgrade", "--all"])
        elif self.pm == "brew":
            self._run_elevated(["brew", "update"])
            self._run_elevated(["brew", "upgrade"])

    def search_package(self):
        term = prompt_line("Имя пакета для поиска: ")
        term = security.sanitize_package_name(term)
        if not term:
            self.error("Некорректное имя пакета.")
            self.wait()
            return
        table = {
            "pacman": ["pacman", "-Ss"],
            "apt": ["apt-cache", "search"],
            "dnf": ["dnf", "search"],
            "yum": ["yum", "search"],
            "zypper": ["zypper", "search"],
            "winget": ["winget", "search"],
            "brew": ["brew", "search"],
        }
        res = run(table[self.pm] + [term], timeout=60)
        self._show_result(res)

    def install_package(self):
        pkg = prompt_line("Имя пакета для установки (для winget — Id): ")
        pkg = security.sanitize_package_name(pkg)
        if not pkg:
            self.error("Некорректное имя пакета.")
            self.wait()
            return
        table = {
            "pacman": ["pacman", "-S"],
            "apt": ["apt", "install"],
            "dnf": ["dnf", "install"],
            "yum": ["yum", "install"],
            "zypper": ["zypper", "install"],
            "winget": ["winget", "install"],
            "brew": ["brew", "install"],
        }
        self._run_elevated(table[self.pm] + [pkg])

    def remove_package(self):
        pkg = prompt_line("Имя пакета для удаления: ")
        pkg = security.sanitize_package_name(pkg)
        if not pkg:
            self.error("Некорректное имя пакета.")
            self.wait()
            return
        table = {
            "pacman": ["pacman", "-R"],
            "apt": ["apt", "remove"],
            "dnf": ["dnf", "remove"],
            "yum": ["yum", "remove"],
            "zypper": ["zypper", "remove"],
            "winget": ["winget", "uninstall"],
            "brew": ["brew", "uninstall"],
        }
        self._run_elevated(table[self.pm] + [pkg])

    def list_installed(self):
        table = {
            "pacman": ["pacman", "-Q"],
            "apt": ["dpkg", "-l"],
            "dnf": ["rpm", "-qa"],
            "yum": ["rpm", "-qa"],
            "zypper": ["rpm", "-qa"],
            "winget": ["winget", "list"],
            "brew": ["brew", "list"],
        }
        res = run(table[self.pm], timeout=60)
        self._show_result(res)

    # -- orphans / autoremove --------------------------------------------------

    def list_orphans(self):
        """Arch: list orphan packages (pacman -Qdt)."""
        res = run(["pacman", "-Qdt"], timeout=30)
        self._show_result(res)

    def _pkg_autoremove(self):
        if self.pm == "apt":
            res = run(["apt-get", "-s", "autoremove"], timeout=60)
            self._show_result(res)
            if confirm("Удалить неиспользуемые пакеты (apt autoremove)?"):
                result = run_interactive(elevate(["apt", "autoremove"]))
                self._show_result(result)
        elif self.pm in ("dnf", "yum"):
            res = run([self.pm, "repoquery", "--unneeded"], timeout=60)
            self._show_result(res)
            if confirm(f"Удалить неиспользуемые пакеты ({self.pm} autoremove)?"):
                result = run_interactive(elevate([self.pm, "autoremove"]))
                self._show_result(result)
        elif self.pm == "zypper":
            # View only: removing system packages on openSUSE is riskier,
            # so GODMODE only lists the orphans here.
            res = run(["zypper", "packages", "--orphan"], timeout=60)
            self._show_result(res)
        elif self.pm == "brew":
            if confirm("Удалить неиспользуемые зависимости (brew autoremove)?"):
                result = run_interactive(["brew", "autoremove"])
                self._show_result(result)
        else:
            # No silent no-op: tell the user this action does not exist
            # for the detected package manager.
            self.error(f"Автоочистка не поддерживается для {self.pm}.")
            self.wait()

    # -- cache -----------------------------------------------------------------

    def _cache_dirs(self):
        return {
            "pacman": ["/var/cache/pacman/pkg"],
            "apt": ["/var/cache/apt/archives"],
            "dnf": ["/var/cache/dnf"],
            "yum": ["/var/cache/yum"],
            "zypper": ["/var/cache/zypp"],
        }.get(self.pm)

    def _pkg_cache(self):
        dirs = self._cache_dirs()
        if self.pm == "brew":
            res = run(["brew", "cleanup", "-n"], timeout=60)
            self._show_result(res)
            if confirm("Очистить кэш brew (brew cleanup)?"):
                result = run_interactive(["brew", "cleanup"])
                self._show_result(result)
            return
        if not dirs:
            self.error("Кэш недоступен для этого пакетного менеджера.")
            self.wait()
            return
        import os

        self.renderer.clear()
        self.draw_header()
        lines = [f"Кэш {self.pm}:"]
        total = 0
        for d in dirs:
            size = self._dir_size(d)
            total += size
            marker = "[exist]" if os.path.exists(d) else "[missing]"
            lines.append(f"{marker} {self._fmt_size(size):<10} {d}")
        lines.append("")
        lines.append(f"Всего: {self._fmt_size(total)}")
        self.put_lines(11, lines)
        self.renderer.flush()
        clean_cmd = {
            "apt": ["apt", "clean"],
            "dnf": ["dnf", "clean", "all"],
            "yum": ["yum", "clean", "all"],
            "zypper": ["zypper", "clean"],
        }.get(self.pm)
        if clean_cmd and confirm(f"Очистить кэш {self.pm}?"):
            result = run_interactive(elevate(clean_cmd))
            self._show_result(result)

    @staticmethod
    def _dir_size(path):
        import os

        total = 0
        try:
            for dirpath, _, filenames in os.walk(path):
                for f in filenames:
                    try:
                        total += os.path.getsize(os.path.join(dirpath, f))
                    except OSError:
                        pass
        except Exception:
            pass
        return total

    @staticmethod
    def _fmt_size(n):
        from godmode.core.utils import format_bytes

        return format_bytes(n)

    def cache_menu(self):
        """Arch: pacman cache view/clean menu (kept as in the original)."""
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
                result = run_interactive(elevate(["pacman", "-Sc"]))
                self._show_result(result)
            else:
                self.error("Отменено.")
                self.wait()

    def aur_menu(self):
        """Arch: AUR operations through yay (kept as in the original)."""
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
        if sub == "1":
            pkg = prompt_line("Имя пакета AUR: ")
            pkg = security.sanitize_package_name(pkg)
            if pkg and confirm(f"Установить {pkg} через yay?"):
                result = run_interactive(["yay", "-S", pkg])
                self._show_result(result)
        elif sub == "2":
            if confirm("Обновить AUR пакеты через yay?"):
                result = run_interactive(["yay", "-Sua"])
                self._show_result(result)
