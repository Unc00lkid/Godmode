"""SERVICES module for GODMODE."""
import subprocess

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import confirm, prompt_line, run
from godmode.core.platform import Platform
from godmode.core import security


class ServicesModule(BaseModule):
    name = "SERVICES"
    menu_items = [
        ("1", "Запущенные сервисы"),
        ("2", "Остановленные сервисы"),
        ("3", "Статус сервиса"),
        ("4", "Запустить сервис"),
        ("5", "Остановить сервис"),
        ("6", "Перезапустить сервис"),
        ("7", "Включить/выключить автозапуск"),
        ("8", "Логи сервиса"),
    ]

    def __init__(self, renderer):
        super().__init__(renderer)
        self.platform = Platform()

    def _check_supported(self):
        if not self.platform.has_systemd():
            self.renderer.clear()
            self.draw_header()
            self.renderer.put_centered(12, ("systemd не обнаружен. Модуль недоступен.", styles.FG_RED))
            self.renderer.put_centered(14, (f"Платформа: {self.platform}", styles.FG_YELLOW))
            self.renderer.flush()
            self.wait()
            return False
        return True

    def handle(self, choice):
        if not self._check_supported():
            return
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

    def _service_cmd(self, action, service):
        return ["sudo", "systemctl", action, service]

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
            try:
                result = subprocess.run(self._service_cmd(action, svc))
                self.error("Выполнено." if result.returncode == 0 else f"Ошибка {result.returncode}")
            except Exception as e:
                self.error(f"Ошибка: {e}")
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
            try:
                result = subprocess.run(["sudo", "systemctl", action, svc])
                self.error("Выполнено." if result.returncode == 0 else f"Ошибка {result.returncode}")
            except Exception as e:
                self.error(f"Ошибка: {e}")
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
