"""SERVICES module for GODMODE.

Adaptive service management: systemd on Linux, Windows services via
PowerShell, launchd (+ optional Homebrew services) on macOS. The menu
is built from what is actually available on the running system.
"""
import os

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import confirm, prompt_line, run, run_interactive, powershell
from godmode.core.platform import Platform
from godmode.core import security


class ServicesModule(BaseModule):
    name = "SERVICES"

    def __init__(self, renderer):
        super().__init__(renderer)
        self.platform = Platform()
        if self.platform.is_windows():
            self.backend = "windows"
        elif self.platform.is_macos() and self.platform.has_launchctl():
            self.backend = "launchd"
        elif self.platform.has_systemd():
            self.backend = "systemd"
        else:
            self.backend = None
        self.menu_items = self._build_menu()

    # -- menu construction ---------------------------------------------------

    def _build_menu(self):
        if self.backend == "systemd":
            return [
                ("1", "Запущенные сервисы"),
                ("2", "Остановленные сервисы"),
                ("3", "Статус сервиса"),
                ("4", "Запустить сервис"),
                ("5", "Остановить сервис"),
                ("6", "Перезапустить сервис"),
                ("7", "Включить/выключить автозапуск"),
                ("8", "Логи сервиса"),
            ]
        if self.backend == "windows":
            return [
                ("1", "Запущенные службы"),
                ("2", "Остановленные службы"),
                ("3", "Статус службы"),
                ("4", "Запустить службу"),
                ("5", "Остановить службу"),
                ("6", "Перезапустить службу"),
                ("7", "Тип запуска службы"),
                ("8", "События системы (журнал)"),
            ]
        if self.backend == "launchd":
            items = [
                ("1", "Список сервисов (launchctl)"),
                ("2", "Статус сервиса"),
                ("3", "Перезапустить сервис"),
            ]
            if self.platform.has_command("brew"):
                items += [
                    ("4", "brew services — список"),
                    ("5", "brew services — перезапустить"),
                ]
            return items
        return []

    def _check_supported(self):
        if not self.backend:
            self.renderer.clear()
            self.draw_header()
            self.renderer.put_centered(12, ("Система управления сервисами не обнаружена.", styles.FG_RED))
            self.renderer.put_centered(14, (f"Платформа: {self.platform.pretty()}", styles.FG_YELLOW))
            self.renderer.flush()
            self.wait()
            return False
        return True

    def handle(self, choice):
        if not self._check_supported():
            return
        if self.backend == "systemd":
            self._handle_systemd(choice)
        elif self.backend == "windows":
            self._handle_windows(choice)
        elif self.backend == "launchd":
            self._handle_launchd(choice)

    # -- systemd backend (Linux) -----------------------------------------------

    def _handle_systemd(self, choice):
        actions = {
            "1": lambda: self.list_services("running"),
            "2": lambda: self.list_services("failed"),
            "3": self.service_status,
            "4": lambda: self.service_action("start"),
            "5": lambda: self.service_action("stop"),
            "6": lambda: self.service_action("restart"),
            "7": self.toggle_autostart,
            "8": self.service_logs,
        }
        action = actions.get(choice)
        if action:
            action()
        else:
            self.error("Неверный выбор.")

    def list_services(self, state="running"):
        if state == "running":
            res = run(["systemctl", "list-units", "--type=service", "--state=running", "--no-pager", "--no-legend"], timeout=30)
        else:
            res = run(["systemctl", "list-units", "--type=service", "--state=failed", "--no-pager", "--no-legend"], timeout=30)
        lines = res.stdout.splitlines()[: self.height - 8]
        self.renderer.clear()
        self.draw_header()
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def service_status(self):
        svc = prompt_line("Имя сервиса: ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя сервиса.")
            self.wait()
            return
        res = run(["systemctl", "status", svc, "--no-pager"], timeout=30)
        self.renderer.clear()
        self.draw_header()
        lines = (res.stdout + "\n" + res.stderr).splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def service_action(self, action):
        svc = prompt_line("Имя сервиса: ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя сервиса.")
            self.wait()
            return
        ru_action = {"start": "запустить", "stop": "остановить", "restart": "перезапустить"}.get(action, action)
        if confirm(f"{ru_action.capitalize()} сервис {svc}?"):
            from godmode.core.utils import elevate

            result = run_interactive(elevate(["systemctl", action, svc]))
            self.error("Выполнено." if result.returncode == 0 else f"Ошибка {result.returncode}")
            self.wait()

    def toggle_autostart(self):
        svc = prompt_line("Имя сервиса: ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя сервиса.")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, ("1. Включить автозапуск    2. Выключить автозапуск", styles.FG_BRIGHT))
        self.renderer.put_centered(14, ("0. Назад", styles.FG_LIME))
        self.renderer.flush()
        self.renderer.bottom_prompt("Выбор: ")
        self.renderer.finalize()
        try:
            sub = input("").strip()
        except (EOFError, KeyboardInterrupt):
            return
        action = None
        if sub == "1":
            action = "enable"
        elif sub == "2":
            action = "disable"
        if action and confirm(f"{action.capitalize()} сервис {svc}?"):
            from godmode.core.utils import elevate

            result = run_interactive(elevate(["systemctl", action, svc]))
            self.error("Выполнено." if result.returncode == 0 else f"Ошибка {result.returncode}")
            self.wait()

    def service_logs(self):
        svc = prompt_line("Имя сервиса: ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя сервиса.")
            self.wait()
            return
        res = run(["journalctl", "-u", svc, "--no-pager", "-n", "50"], timeout=30)
        self.renderer.clear()
        self.draw_header()
        lines = (res.stdout + "\n" + res.stderr).splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    # -- windows backend ---------------------------------------------------------

    def _ps_show(self, script, title=""):
        res = run(powershell(script), timeout=60)
        self.renderer.clear()
        self.draw_header()
        if title:
            self.renderer.put(11, 2, (title, styles.FG_LIME + styles.BOLD))
        lines = (res.stdout + "\n" + res.stderr).splitlines()[: self.height - 9]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def _handle_windows(self, choice):
        actions = {
            "1": lambda: self._ps_show(
                "Get-Service | Where-Object {$_.Status -eq 'Running'} | "
                "Select-Object Name,DisplayName,Status | Format-Table -AutoSize",
                "Запущенные службы:",
            ),
            "2": lambda: self._ps_show(
                "Get-Service | Where-Object {$_.Status -eq 'Stopped'} | "
                "Select-Object Name,DisplayName,Status | Format-Table -AutoSize",
                "Остановленные службы:",
            ),
            "3": self._win_status,
            "4": lambda: self._win_action("Start-Service", "запустить"),
            "5": lambda: self._win_action("Stop-Service", "остановить"),
            "6": lambda: self._win_action("Restart-Service", "перезапустить"),
            "7": self._win_startup_type,
            "8": lambda: self._ps_show(
                "Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Service Control Manager'} "
                "-MaxEvents 30 | Format-List TimeCreated,Message",
                "Последние события системы:",
            ),
        }
        action = actions.get(choice)
        if action:
            action()
        else:
            self.error("Неверный выбор.")

    @staticmethod
    def _quote_svc(svc):
        # svc has passed sanitize_service_name (letters/digits/._@:/+- only),
        # so a single-quoted PowerShell string is injection-safe.
        return "'" + svc + "'"

    def _win_status(self):
        svc = prompt_line("Имя службы: ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя службы.")
            self.wait()
            return
        self._ps_show(f"Get-Service -Name {self._quote_svc(svc)} | Format-List Name,DisplayName,Status,StartType", f"Статус {svc}:")

    def _win_action(self, ps_cmd, ru_verb):
        svc = prompt_line("Имя службы: ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя службы.")
            self.wait()
            return
        if not self.platform.is_windows_admin():
            self.renderer.put_centered(
                self.height - 2,
                ("Требуются права администратора (перезапусти терминал от имени администратора)", styles.FG_YELLOW),
            )
            self.renderer.flush()
        if confirm(f"{ru_verb.capitalize()} службу {svc}?"):
            res = run(powershell(f"{ps_cmd} -Name {self._quote_svc(svc)}"), timeout=60)
            self.error("Выполнено." if res.returncode == 0 else f"Ошибка {res.returncode}")
            self.wait()

    def _win_startup_type(self):
        svc = prompt_line("Имя службы: ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя службы.")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, ("1. Автоматически    2. Вручную    3. Отключена", styles.FG_BRIGHT))
        self.renderer.put_centered(14, ("0. Назад", styles.FG_LIME))
        self.renderer.flush()
        self.renderer.bottom_prompt("Выбор: ")
        self.renderer.finalize()
        try:
            sub = input("").strip()
        except (EOFError, KeyboardInterrupt):
            return
        stype = {"1": "Automatic", "2": "Manual", "3": "Disabled"}.get(sub)
        if stype and confirm(f"Установить тип запуска {stype} для {svc}?"):
            res = run(powershell(f"Set-Service -Name {self._quote_svc(svc)} -StartupType {stype}"), timeout=60)
            self.error("Выполнено." if res.returncode == 0 else f"Ошибка {res.returncode}")
            self.wait()

    # -- launchd backend (macOS) --------------------------------------------------

    def _handle_launchd(self, choice):
        actions = {
            "1": self._mac_list,
            "2": self._mac_status,
            "3": self._mac_restart,
            "4": self._brew_list,
            "5": self._brew_restart,
        }
        action = actions.get(choice)
        if action and (choice in ("4", "5") and not self.platform.has_command("brew")):
            action = None
        if action:
            action()
        else:
            self.error("Неверный выбор.")

    def _mac_list(self):
        res = run(["launchctl", "list"], timeout=30)
        self.renderer.clear()
        self.draw_header()
        lines = res.stdout.splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def _mac_status(self):
        svc = prompt_line("Метка сервиса (label): ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя сервиса.")
            self.wait()
            return
        domain = f"gui/{os.getuid()}"
        res = run(["launchctl", "print", f"{domain}/{svc}"], timeout=30)
        if res.returncode != 0:
            res = run(["launchctl", "print", f"system/{svc}"], timeout=30)
        self.renderer.clear()
        self.draw_header()
        lines = (res.stdout + "\n" + res.stderr).splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def _mac_restart(self):
        svc = prompt_line("Метка сервиса (label): ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя сервиса.")
            self.wait()
            return
        domain = f"gui/{os.getuid()}"
        if confirm(f"Перезапустить сервис {svc} (launchctl kickstart)?"):
            res = run(["launchctl", "kickstart", "-k", f"{domain}/{svc}"], timeout=30)
            self.error("Выполнено." if res.returncode == 0 else f"Ошибка {res.returncode}")
            self.wait()

    def _brew_list(self):
        res = run(["brew", "services", "list"], timeout=30)
        self.renderer.clear()
        self.draw_header()
        lines = res.stdout.splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def _brew_restart(self):
        svc = prompt_line("Имя сервиса brew: ")
        svc = security.sanitize_service_name(svc)
        if not svc:
            self.error("Некорректное имя сервиса.")
            self.wait()
            return
        if confirm(f"Перезапустить {svc} через brew services?"):
            res = run(["brew", "services", "restart", svc], timeout=60)
            self.error("Выполнено." if res.returncode == 0 else f"Ошибка {res.returncode}")
            self.wait()
