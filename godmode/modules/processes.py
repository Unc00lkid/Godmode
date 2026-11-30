"""PROCESSES module for GODMODE."""
import signal
import os

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import confirm, prompt_line, format_bytes
from godmode.core import system as sysinfo


def get_processes(sort_by="cpu", search=None):
    if not sysinfo.has_psutil():
        return []
    import psutil
    procs = []
    for p in psutil.process_iter(["pid", "name", "username", "cpu_percent", "memory_info"]):
        try:
            info = p.info
            if search and search.lower() not in (info.get("name") or "").lower():
                continue
            mem = info.get("memory_info")
            procs.append({
                "pid": info.get("pid"),
                "name": info.get("name") or "?",
                "user": info.get("username") or "?",
                "cpu": info.get("cpu_percent") or 0.0,
                "mem": mem.rss if mem else 0,
            })
        except Exception:
            pass
    reverse = True
    if sort_by == "cpu":
        procs.sort(key=lambda x: x["cpu"], reverse=reverse)
    elif sort_by == "mem":
        procs.sort(key=lambda x: x["mem"], reverse=reverse)
    elif sort_by == "pid":
        procs.sort(key=lambda x: x["pid"])
    elif sort_by == "name":
        procs.sort(key=lambda x: x["name"].lower())
    return procs


class ProcessesModule(BaseModule):
    name = "PROCESSES"
    menu_items = [
        ("1", "Список процессов (CPU)"),
        ("2", "Список процессов (RAM)"),
        ("3", "Поиск процесса"),
        ("4", "Завершить процесс"),
    ]

    def __init__(self, renderer):
        super().__init__(renderer)
        self.processes = []
        self.sort_by = "cpu"

    def handle(self, choice):
        if choice == "1":
            self.sort_by = "cpu"
            self.list_processes()
        elif choice == "2":
            self.sort_by = "mem"
            self.list_processes()
        elif choice == "3":
            self.search_process()
        elif choice == "4":
            self.kill_process()
        else:
            self.error("Неверный выбор.")

    def _draw_list(self, procs, page=0, per_page=10):
        self.renderer.clear()
        self.draw_header()
        header = f"{'PID':<8} {'ИМЯ':<22} {'CPU%':<7} {'RAM':<10} {'ПОЛЬЗОВАТЕЛЬ':<15}"
        self.renderer.put(11, 2, (header, styles.FG_LIME + styles.BOLD))
        total = len(procs)
        start = page * per_page
        end = min(start + per_page, total)
        for i, p in enumerate(procs[start:end], start=0):
            line = f"{p['pid']:<8} {p['name'][:21]:<22} {p['cpu']:<7.1f} {format_bytes(p['mem']):<10} {str(p['user'])[:14]:<15}"
            self.renderer.put(12 + i, 2, (line, styles.FG_BRIGHT))
        self.renderer.put(
            self.height - 2,
            2,
            (f"Страница {page + 1}/{(total - 1) // per_page + 1 if total else 1} | n-след p-пред 0-назад", styles.FG_YELLOW),
        )
        self.renderer.flush()
        return start, end

    def list_processes(self):
        if not sysinfo.has_psutil():
            self.error("psutil не установлен.")
            self.wait()
            return
        self.processes = get_processes(sort_by=self.sort_by)
        page = 0
        per_page = 10
        while True:
            self._draw_list(self.processes, page, per_page)
            self.renderer.bottom_prompt("Действие: ")
            self.renderer.finalize()
            try:
                cmd = input("").strip().lower()
            except (EOFError, KeyboardInterrupt):
                return
            if cmd == "0":
                return
            if cmd == "n":
                page = min(page + 1, (len(self.processes) - 1) // per_page)
            elif cmd == "p":
                page = max(page - 1, 0)

    def search_process(self):
        term = prompt_line("Введи имя процесса: ")
        if not term:
            return
        procs = get_processes(sort_by=self.sort_by, search=term)
        page = 0
        per_page = 10
        while True:
            start, end = self._draw_list(procs, page, per_page)
            self.renderer.bottom_prompt("Действие: ")
            self.renderer.finalize()
            try:
                cmd = input("").strip().lower()
            except (EOFError, KeyboardInterrupt):
                return
            if cmd == "0":
                return
            if cmd == "n":
                page = min(page + 1, (len(procs) - 1) // per_page)
            elif cmd == "p":
                page = max(page - 1, 0)

    def kill_process(self):
        pid_str = prompt_line("PID процесса для завершения: ")
        if not pid_str or not pid_str.isdigit():
            self.error("Некорректный PID.")
            self.wait()
            return
        pid = int(pid_str)
        if pid == os.getpid():
            self.error("Нельзя завершить самого себя.")
            self.wait()
            return
        if pid < 100:
            if not confirm(f"PID {pid} выглядит как системный процесс. Продолжить?"):
                self.error("Отменено.")
                self.wait()
                return
        force = False
        ans = prompt_line("Принудительно (9)? [y/N]: ")
        if ans and ans.lower() in ("y", "yes", "д", "да"):
            force = True
        signame = "SIGKILL" if force else "SIGTERM"
        if not confirm(f"Отправить {signame} процессу {pid}?"):
            self.error("Отменено.")
            self.wait()
            return
        # Primary path: psutil (cross-platform, works on Windows too).
        try:
            import psutil
        except ImportError:
            psutil = None
        if psutil is not None:
            try:
                proc = psutil.Process(pid)
                if force:
                    proc.kill()
                else:
                    proc.terminate()
                self.error(f"Сигнал {signame} отправлен PID {pid} ({proc.name()}).")
            except psutil.NoSuchProcess:
                self.error("Процесс не найден.")
            except psutil.AccessDenied:
                self.error("Недостаточно прав (попробуй sudo).")
            except Exception as e:
                self.error(f"Ошибка: {e}")
        else:
            # Fallback: POSIX signals.
            try:
                sig = signal.SIGKILL if force else signal.SIGTERM
                os.kill(pid, sig)
                self.error(f"Сигнал {signame} отправлен PID {pid}.")
            except ProcessLookupError:
                self.error("Процесс не найден.")
            except PermissionError:
                self.error("Недостаточно прав (попробуй sudo).")
            except Exception as e:
                self.error(f"Ошибка: {e}")
        self.wait()
