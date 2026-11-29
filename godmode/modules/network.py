"""NETWORK module for GODMODE."""
import shutil
import subprocess

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import prompt_line, run
from godmode.core import security


class NetworkModule(BaseModule):
    name = "NETWORK"
    menu_items = [
        ("1", "IP-адреса и интерфейсы"),
        ("2", "Wi-Fi статус"),
        ("3", "Проверка связи"),
        ("4", "Ping"),
        ("5", "DNS информация"),
        ("6", "Скорость сети"),
        ("7", "NetworkManager"),
    ]

    def __init__(self, renderer):
        super().__init__(renderer)
        self.nmcli_available = shutil.which("nmcli") is not None

    def handle(self, choice):
        actions = {
            "1": self.ip_info,
            "2": self.wifi_status,
            "3": self.connectivity_test,
            "4": self.ping_host,
            "5": self.dns_info,
            "6": self.speed_test,
            "7": self.network_manager,
        }
        action = actions.get(choice)
        if action:
            action()
        else:
            self.error("Неверный выбор.")

    def _show_output(self, cmd, title=""):
        res = run(cmd, timeout=30)
        self.renderer.clear()
        self.draw_header()
        if title:
            self.renderer.put(11, 2, (title, styles.FG_LIME + styles.BOLD))
        lines = (res.stdout + "\n" + res.stderr).splitlines()[: self.height - 9]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def ip_info(self):
        self._show_output(["ip", "addr"], "IP-адреса и интерфейсы:")

    def wifi_status(self):
        if not shutil.which("iw"):
            self.error("iw не установлен.")
            self.wait()
            return
        self._show_output(["iw", "dev"], "Wi-Fi статус:")

    def connectivity_test(self):
        self.renderer.clear()
        self.draw_header()
        hosts = ["archlinux.org", "8.8.8.8"]
        row = 12
        for host in hosts:
            res = run(["ping", "-c", "1", "-W", "2", host], timeout=10)
            status = "доступен" if res.returncode == 0 else "недоступен"
            self.renderer.put(row, 2, (f"{host}: {status}", styles.FG_BRIGHT))
            row += 1
        self.renderer.flush()
        self.wait()

    def ping_host(self):
        host = prompt_line("Хост для ping: ")
        host = security.sanitize_host(host)
        if not host:
            self.error("Некорректный хост.")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, (f"Ping {host}...", styles.FG_YELLOW))
        self.renderer.flush()
        try:
            result = subprocess.run(["ping", "-c", "4", host], timeout=30)
            self.error("Завершено." if result.returncode == 0 else f"Ошибка {result.returncode}")
        except Exception as e:
            self.error(f"Ошибка: {e}")
        self.wait()

    def dns_info(self):
        self._show_output(["cat", "/etc/resolv.conf"], "DNS:")

    def speed_test(self):
        self.renderer.clear()
        self.draw_header()
        if shutil.which("speedtest-cli"):
            self.renderer.put_centered(12, ("Запуск speedtest-cli...", styles.FG_YELLOW))
            self.renderer.flush()
            try:
                result = subprocess.run(["speedtest-cli", "--simple"], timeout=120)
                self.error("Завершено." if result.returncode == 0 else f"Ошибка {result.returncode}")
            except Exception as e:
                self.error(f"Ошибка: {e}")
        else:
            self.error("speedtest-cli не установлен.")
        self.wait()

    def network_manager(self):
        if not self.nmcli_available:
            self.error("nmcli не установлен.")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, ("1. Статус    2. Устройства    3. Активные подключения", styles.FG_BRIGHT))
        self.renderer.put_centered(14, ("0. Назад", styles.FG_LIME))
        self.renderer.flush()
        self.renderer.bottom_prompt("Выбор: ")
        self.renderer.finalize()
        try:
            sub = input("").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if sub == "1":
            self._show_output(["nmcli", "general", "status"], "NetworkManager статус:")
        elif sub == "2":
            self._show_output(["nmcli", "device", "status"], "Устройства:")
        elif sub == "3":
            self._show_output(["nmcli", "connection", "show", "--active"], "Активные подключения:")
