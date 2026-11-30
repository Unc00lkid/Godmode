"""NETWORK module for GODMODE.

Adaptive network tools: ip/iw/nmcli on Linux, ifconfig/airport/
networksetup on macOS, ipconfig/netsh/PowerShell on Windows.
"""
import os
import shutil
import sys

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import prompt_line, run, run_interactive, powershell
from godmode.core.platform import Platform
from godmode.core import security


class NetworkModule(BaseModule):
    name = "NETWORK"

    def __init__(self, renderer):
        super().__init__(renderer)
        self.platform = Platform()
        self.nmcli_available = shutil.which("nmcli") is not None
        self.menu_items = self._build_menu()

    def _build_menu(self):
        items = [
            ("1", "IP-адреса и интерфейсы"),
            ("2", "Wi-Fi статус"),
            ("3", "Проверка связи"),
            ("4", "Ping"),
            ("5", "DNS информация"),
        ]
        if shutil.which("speedtest-cli"):
            items.append(("6", "Скорость сети"))
        if self.platform.is_linux():
            if self.nmcli_available:
                items.append(("7", "NetworkManager"))
        elif self.platform.is_windows():
            items.append(("7", "Сетевые адаптеры"))
        elif self.platform.is_macos():
            items.append(("7", "Сетевые сервисы"))
        return items

    def handle(self, choice):
        actions = {
            "1": self.ip_info,
            "2": self.wifi_status,
            "3": self.connectivity_test,
            "4": self.ping_host,
            "5": self.dns_info,
            "6": self.speed_test,
            "7": self._manager_action(),
        }
        action = actions.get(choice)
        if action:
            action()
        else:
            self.error("Неверный выбор.")

    def _manager_action(self):
        if self.platform.is_linux():
            return self.network_manager if self.nmcli_available else None
        if self.platform.is_windows():
            return self.win_adapters
        if self.platform.is_macos():
            return self.mac_network_services
        return None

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
        if self.platform.is_linux():
            self._show_output(["ip", "addr"], "IP-адреса и интерфейсы:")
        elif self.platform.is_macos():
            self._show_output(["ifconfig"], "IP-адреса и интерфейсы:")
        else:
            self._show_output(["ipconfig", "/all"], "IP-адреса и интерфейсы:")

    def wifi_status(self):
        if self.platform.is_linux():
            if not shutil.which("iw"):
                self.error("iw не установлен.")
                self.wait()
                return
            self._show_output(["iw", "dev"], "Wi-Fi статус:")
        elif self.platform.is_macos():
            airport = "/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport"
            if not os.path.exists(airport):
                self.error("Утилита airport не найдена.")
                self.wait()
                return
            self._show_output([airport, "-I"], "Wi-Fi статус:")
        else:
            self._show_output(["netsh", "wlan", "show", "interfaces"], "Wi-Fi статус:")

    def connectivity_test(self):
        self.renderer.clear()
        self.draw_header()
        hosts = ["archlinux.org", "8.8.8.8"]
        row = 12
        for host in hosts:
            res = self._ping_once(host)
            status = "доступен" if res.returncode == 0 else "недоступен"
            self.renderer.put(row, 2, (f"{host}: {status}", styles.FG_BRIGHT))
            row += 1
        self.renderer.flush()
        self.wait()

    def _ping_args(self, count):
        """Platform-dependent ping arguments."""
        if sys.platform == "win32":
            return ["-n", str(count), "-w", "2000"]
        return ["-c", str(count), "-W", "2"]

    def _ping_once(self, host):
        return run(["ping"] + self._ping_args(1) + [host], timeout=10)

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
        result = run_interactive(["ping"] + self._ping_args(4) + [host])
        self.error("Завершено." if result.returncode == 0 else f"Ошибка {result.returncode}")
        self.wait()

    def dns_info(self):
        if self.platform.is_linux():
            self._show_output(["cat", "/etc/resolv.conf"], "DNS:")
        elif self.platform.is_macos():
            self._show_output(["scutil", "--dns"], "DNS:")
        else:
            self._show_output(
                powershell("Get-DnsClientServerAddress | Format-Table -AutoSize"),
                "DNS:",
            )

    def speed_test(self):
        self.renderer.clear()
        self.draw_header()
        if shutil.which("speedtest-cli"):
            self.renderer.put_centered(12, ("Запуск speedtest-cli...", styles.FG_YELLOW))
            self.renderer.flush()
            result = run_interactive(["speedtest-cli", "--simple"])
            self.error("Завершено." if result.returncode == 0 else f"Ошибка {result.returncode}")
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

    def win_adapters(self):
        self._show_output(powershell("Get-NetAdapter | Format-Table -AutoSize"), "Сетевые адаптеры:")

    def mac_network_services(self):
        self._show_output(["networksetup", "-listallnetworkservices"], "Сетевые сервисы:")
