"""CLEANER module for GODMODE.

Adaptive cleanup: package caches per distribution (pacman/apt/dnf/
zypper/brew), user cache, temporary files, orphans, large files and
disk usage — all adjusted to the running platform.

Deletion safety: every cleanup target passes a guard check (root, the
home directory itself and critical system directories are never
cleared), symlinks and Windows junctions are removed without following
them, and nothing is ever deleted outside the chosen target directory.
"""
import os
import shutil

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import confirm, prompt_line, run, elevate, run_interactive, format_bytes
from godmode.core.platform import Platform
from godmode.core import security


# Directories whose contents must never be cleared (POSIX).
# Includes the canonical targets of the classic symlink aliases
# (/bin -> /usr/bin on merged-usr systems, etc.).
_UNIX_CRITICAL = {
    "/", "/usr", "/etc", "/var", "/bin", "/sbin", "/boot", "/dev",
    "/proc", "/sys", "/lib", "/lib64", "/run", "/opt", "/srv", "/home",
    "/usr/bin", "/usr/sbin", "/usr/lib", "/usr/lib64",
    "/usr/local", "/usr/share",
}


def _windows_critical():
    """Windows directories whose contents must never be cleared."""
    critical = set()
    for var, default in (
        ("WINDIR", r"C:\Windows"),
        ("ProgramFiles", r"C:\Program Files"),
        ("ProgramFiles(x86)", r"C:\Program Files (x86)"),
        ("ProgramData", r"C:\ProgramData"),
    ):
        try:
            critical.add(os.path.realpath(os.environ.get(var) or default))
        except Exception:
            critical.add(os.path.realpath(default))
    # The Users tree itself is off-limits (specific user subfolders are fine).
    return critical


def _critical_paths():
    """Critical directories resolved to their real paths."""
    if os.name == "nt":
        paths = _windows_critical()
        users_root = os.path.realpath(
            os.path.join(os.environ.get("SystemDrive", "C:") + os.sep, "Users"))
        paths.add(users_root)
    else:
        paths = set(_UNIX_CRITICAL)
    resolved = set()
    for p in paths:
        try:
            resolved.add(os.path.realpath(p))
        except Exception:
            resolved.add(p)
    return resolved


def is_safe_target(path, home=None):
    """True when clearing the CONTENTS of `path` is safe.

    Rejects the filesystem root (both POSIX "/" and Windows drive
    roots), the user's home directory as a whole, and critical system
    directories (including their symlink aliases such as /bin).
    """
    try:
        resolved = os.path.realpath(path)
    except Exception:
        return False
    if home is None:
        home = os.path.realpath(os.path.expanduser("~"))
    if resolved == home:
        return False
    # Root of the filesystem: dirname(x) == x for "/" and "C:\".
    if os.path.dirname(resolved) == resolved:
        return False
    if os.name == "nt":
        # The whole Users tree, not just C:\Users itself.
        users_root = os.path.realpath(
            os.path.join(os.environ.get("SystemDrive", "C:") + os.sep, "Users"))
        if resolved == users_root or os.path.dirname(resolved) == users_root:
            return False
    return resolved not in _critical_paths()


def is_safe_temp_target(path):
    """Additional check for temp directories: the basename must be a
    recognized temp directory name (defense against a hostile TMPDIR
    pointing at e.g. the home directory)."""
    resolved = os.path.realpath(path)
    if not is_safe_target(resolved):
        return False
    base = os.path.basename(resolved.rstrip("/\\"))
    # /tmp, .../Temp, macOS .../T
    return base.lower() in ("tmp", "temp", "t")


def is_safe_cache_target(path, home=None):
    """The user cache must be exactly ~/.cache: a ".cache" directory
    located directly inside the real home directory."""
    if home is None:
        home = os.path.realpath(os.path.expanduser("~"))
    try:
        resolved = os.path.realpath(path)
    except Exception:
        return False
    if os.path.dirname(resolved) != home:
        return False
    return os.path.basename(resolved) == ".cache"


class CleanerModule(BaseModule):
    name = "CLEANER"

    def __init__(self, renderer):
        super().__init__(renderer)
        self.platform = Platform()
        self.pm = self.platform.package_manager()
        self.menu_items = self._build_menu()

    # -- menu construction ---------------------------------------------------

    def _build_menu(self):
        actions = []  # list of (label, handler) in menu order

        if self.pm == "pacman":
            actions.append(("Кэш pacman", self.pacman_cache))
        elif self.pm == "apt":
            actions.append(("Кэш apt", self.apt_cache))
        elif self.pm in ("dnf", "yum"):
            actions.append(("Кэш dnf", self.dnf_cache))
        elif self.pm == "zypper":
            actions.append(("Кэш zypper", self.zypper_cache))
        elif self.pm == "brew":
            actions.append(("Кэш brew (cleanup)", self.brew_cleanup))

        if not self.platform.is_windows():
            actions.append(("Кэш пользователя", self.user_cache))
        actions.append(("Временные файлы", self.temp_files))

        if self.pm == "pacman":
            actions.append(("Сиротские пакеты", self.orphan_packages))
        elif self.pm == "apt":
            actions.append(("Неиспользуемые пакеты (autoremove)", self.apt_autoremove))
        elif self.pm in ("dnf", "yum"):
            actions.append(("Неиспользуемые пакеты (autoremove)", self.dnf_autoremove))
        elif self.pm == "zypper":
            actions.append(("Пакеты-сироты (обзор)", self.zypper_orphans))

        actions.append(("Большие файлы", self.large_files))
        actions.append(("Использование диска", self.disk_usage))

        self._actions = actions
        return [(str(i + 1), label) for i, (label, _) in enumerate(actions)]

    def handle(self, choice):
        try:
            idx = int(choice) - 1
        except ValueError:
            idx = -1
        if 0 <= idx < len(self._actions):
            self._actions[idx][1]()
        else:
            self.error("Неверный выбор.")

    # -- helpers -------------------------------------------------------------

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

    def _confirm_clean(self, cmd, what):
        if confirm(f"Очистить {what}?"):
            result = run_interactive(elevate(cmd))
            self.error("Очищено." if result.returncode == 0 else f"Ошибка {result.returncode}")
        else:
            self.error("Отменено.")
        self.wait()

    # -- package caches ---------------------------------------------------------

    def pacman_cache(self):
        if not self.platform.is_arch():
            self.error("Кэш pacman доступен только на Arch Linux.")
            self.wait()
            return
        cache_dir = "/var/cache/pacman/pkg"
        self._inspect("Кэш pacman:", [cache_dir])
        if confirm("Очистить кэш pacman?"):
            result = run_interactive(elevate(["pacman", "-Sc"]))
            self.error("Кэш очищен." if result.returncode == 0 else f"Ошибка {result.returncode}")
        else:
            self.error("Отменено.")
        self.wait()

    def apt_cache(self):
        self._inspect("Кэш apt:", ["/var/cache/apt/archives"])
        self._confirm_clean(["apt", "clean"], "кэш apt")

    def dnf_cache(self):
        cache_dir = "/var/cache/dnf" if self.pm == "dnf" else "/var/cache/yum"
        self._inspect("Кэш dnf:", [cache_dir])
        self._confirm_clean([self.pm, "clean", "all"], "кэш dnf")

    def zypper_cache(self):
        self._inspect("Кэш zypper:", ["/var/cache/zypp"])
        self._confirm_clean(["zypper", "clean"], "кэш zypper")

    def brew_cleanup(self):
        res = run(["brew", "cleanup", "-n"], timeout=60)
        self.renderer.clear()
        self.draw_header()
        lines = ("Предпросмотр (brew cleanup -n):\n" + res.stdout).splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        if confirm("Выполнить brew cleanup?"):
            result = run_interactive(["brew", "cleanup"])
            self.error("Очищено." if result.returncode == 0 else f"Ошибка {result.returncode}")
        else:
            self.error("Отменено.")
        self.wait()

    # -- user cache / temp ---------------------------------------------------------

    def _clear_dir_contents(self, target):
        """Remove the entries INSIDE target without ever leaving it.

        Symlinks are unlinked (never followed), Windows junctions are
        removed as reparse points (never recursed into), and entries
        currently in use are skipped. Returns (removed, skipped).
        """
        target = os.path.realpath(target)
        if not os.path.isdir(target):
            return 0, 0
        removed = 0
        skipped = 0
        for item in os.listdir(target):
            path = os.path.join(target, item)
            try:
                if os.path.islink(path):
                    # Remove the link itself, not what it points to.
                    os.unlink(path)
                    removed += 1
                elif hasattr(os.path, "isjunction") and os.path.isjunction(path):
                    # Windows directory junction: remove the junction
                    # itself, never the contents of its target.
                    os.rmdir(path)
                    removed += 1
                elif os.path.isfile(path):
                    os.remove(path)
                    removed += 1
                elif os.path.isdir(path):
                    # rmtree does not follow directory symlinks.
                    shutil.rmtree(path)
                    removed += 1
            except OSError:
                # In use, permission denied or otherwise busy: skip.
                skipped += 1
        return removed, skipped

    def user_cache(self):
        cache_dir = os.path.expanduser("~/.cache")
        if not is_safe_cache_target(cache_dir):
            self.error("Цель очистки не пройдена проверку безопасности — очистка отменена.")
            self.wait()
            return
        total = self._inspect("Кэш пользователя:", [cache_dir])
        self.renderer.put_centered(
            self.height - 2,
            ("ВНИМАНИЕ: удалятся ВСЕ данные приложений в ~/.cache", styles.FG_RED),
        )
        self.renderer.flush()
        if confirm(f"Очистить кэш пользователя ({format_bytes(total)})?"):
            removed, skipped = self._clear_dir_contents(cache_dir)
            if removed:
                self.error(f"Кэш пользователя очищен ({removed} записей, пропущено занятых: {skipped}).")
            else:
                self.error("Нечего очищать.")
        else:
            self.error("Отменено.")
        self.wait()

    def temp_files(self):
        import tempfile

        tmp_dirs = [tempfile.gettempdir()]
        if not self.platform.is_windows():
            tmp_dirs.append(os.path.expanduser("~/tmp"))
        else:
            win_tmp = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Temp")
            tmp_dirs.append(win_tmp)
        # Only a correctly identified temp directory may be cleared.
        user_tmp = tempfile.gettempdir()
        if not is_safe_temp_target(user_tmp):
            self.error(f"Небезопасная временная директория ({user_tmp}) — очистка отменена.")
            self.wait()
            return
        self._inspect("Временные файлы:", tmp_dirs)
        if confirm(f"Удалить содержимое {os.path.realpath(user_tmp)}?"):
            removed, skipped = self._clear_dir_contents(user_tmp)
            self.error(f"Удалено записей: {removed} (пропущено занятых: {skipped}).")
        else:
            self.error("Отменено.")
        self.wait()

    # -- orphans ----------------------------------------------------------------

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
            result = run_interactive(elevate(["pacman", "-Rns"] + orphans))
            self.error("Удалено." if result.returncode == 0 else f"Ошибка {result.returncode}")
        else:
            self.wait()

    def apt_autoremove(self):
        res = run(["apt-get", "-s", "autoremove"], timeout=60)
        self.renderer.clear()
        self.draw_header()
        lines = ("Предпросмотр (apt-get -s autoremove):\n" + res.stdout).splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        if confirm("Удалить неиспользуемые пакеты (apt autoremove)?"):
            result = run_interactive(elevate(["apt", "autoremove"]))
            self.error("Удалено." if result.returncode == 0 else f"Ошибка {result.returncode}")
        else:
            self.error("Отменено.")
        self.wait()

    def dnf_autoremove(self):
        res = run([self.pm, "repoquery", "--unneeded"], timeout=60)
        self.renderer.clear()
        self.draw_header()
        lines = ("Неиспользуемые пакеты:\n" + res.stdout).splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        if confirm(f"Удалить неиспользуемые пакеты ({self.pm} autoremove)?"):
            result = run_interactive(elevate([self.pm, "autoremove"]))
            self.error("Удалено." if result.returncode == 0 else f"Ошибка {result.returncode}")
        else:
            self.error("Отменено.")
        self.wait()

    def zypper_orphans(self):
        res = run(["zypper", "packages", "--orphan"], timeout=60)
        self.renderer.clear()
        self.draw_header()
        lines = ("Пакеты-сироты (обзор, удаление вручную):\n" + res.stdout).splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    # -- files / disk --------------------------------------------------------------

    def large_files(self):
        default_path = os.path.expanduser("~")
        raw_path = prompt_line(f"Путь для поиска [{default_path}]: ") or default_path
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
        self.renderer.clear()
        self.draw_header()
        if self.platform.is_windows():
            from godmode.core import system as sysinfo

            parts = sysinfo.disk_partitions()
            lines = []
            for p in parts:
                lines.append(
                    f"{p['device'][:20]:<20} {p['mountpoint'][:16]:<16} "
                    f"{format_bytes(p['used'])} / {format_bytes(p['total'])} ({p['percent']}%)"
                )
            if not lines:
                lines = ["Не удалось получить сведения о дисках."]
            self.put_lines(12, lines)
        else:
            res = run(["df", "-h"], timeout=30)
            lines = res.stdout.splitlines()[: self.height - 8]
            self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()
