"""SYSTEM module for GODMODE."""
import time
import select
import sys

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core import system as sysinfo
from godmode.core.utils import format_bytes
from godmode.core.platform import Platform


class SystemModule(BaseModule):
    name = "SYSTEM"
    menu_items = [
        ("1", "Обзор системы"),
        ("2", "Живой мониторинг"),
        ("3", "Информация о железе"),
    ]

    def handle(self, choice):
        if choice == "1":
            self.overview()
        elif choice == "2":
            self.live_monitor()
        elif choice == "3":
            self.hardware_info()
        else:
            self.error("Неверный выбор.")

    def _collect(self):
        mem = sysinfo.memory_info()
        swap = sysinfo.swap_info()
        disk = sysinfo.disk_usage("/")
        cpu = sysinfo.cpu_percent()
        cores = sysinfo.cpu_percent_per_core()
        temps = sysinfo.temperatures()
        gpus = sysinfo.gpu_info()
        return {
            "cpu": cpu,
            "cores": cores,
            "mem": mem,
            "swap": swap,
            "disk": disk,
            "temps": temps,
            "gpus": gpus,
        }

    def _build_lines(self):
        data = self._collect()
        platform = Platform()
        lines = []
        lines.append(f"Платформа: {platform}")
        lines.append(f"Хост: {sysinfo.hostname()} | Аптайм: {sysinfo.uptime()}")
        lines.append(f"Ядро: {sysinfo.kernel()}")
        lines.append(f"CPU: {sysinfo.cpu_model()}")
        cores = data["cores"]
        cores_str = "N/A" if cores is None or not cores else "/".join(f"{c:.0f}%" for c in cores)
        lines.append(f"CPU использование: {data['cpu']}% (ядра: {cores_str})")
        mem = data["mem"]
        if mem:
            lines.append(
                f"RAM: {format_bytes(mem.get('used', 0))} / {format_bytes(mem.get('total', 0))} ({mem.get('percent', 0)}%)"
            )
        else:
            lines.append("RAM: N/A")
        swap = data["swap"]
        if swap and swap.get("total"):
            lines.append(
                f"Swap: {format_bytes(swap.get('used', 0))} / {format_bytes(swap.get('total', 0))} ({swap.get('percent', 0)}%)"
            )
        else:
            lines.append("Swap: не используется")
        disk = data["disk"]
        if disk:
            lines.append(
                f"Диск /: {format_bytes(disk.get('used', 0))} / {format_bytes(disk.get('total', 0))} ({disk.get('percent', 0)}%)"
            )
        else:
            lines.append("Диск /: N/A")
        temps = data["temps"]
        lines.append(f"Температуры: {', '.join(temps) if temps else 'N/A'}")
        lines.append(f"GPU: {data['gpus'][0] if data['gpus'] else 'N/A'}")
        return lines

    def overview(self):
        self.renderer.clear()
        self.draw_header()
        lines = self._build_lines()
        self.put_lines(12, lines)
        self.renderer.put_centered(self.height - 1, ("0. Назад", styles.FG_LIME))
        self.renderer.flush()
        self.wait()

    def hardware_info(self):
        lines = [
            f"CPU модель: {sysinfo.cpu_model()}",
            f"Ядер процессора: {sysinfo.cpu_count()}",
            f"Архитектура: {sysinfo.kernel()}",
            f"GPU: {', '.join(sysinfo.gpu_info())}",
        ]
        self.renderer.clear()
        self.draw_header()
        self.put_lines(12, lines)
        self.renderer.put_centered(self.height - 1, ("0. Назад", styles.FG_LIME))
        self.renderer.flush()
        self.wait()

    def live_monitor(self):
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(11, ("Живой мониторинг (Enter — назад)", styles.FG_YELLOW))
        self.renderer.flush()
        while True:
            lines = self._build_lines()
            for i, line in enumerate(lines):
                self.renderer.put(13 + i, 2, (line[: self.width - 4], styles.FG_BRIGHT))
            self.renderer.flush()
            # Wait up to 2 seconds for a key press.
            ready, _, _ = select.select([sys.stdin], [], [], 2)
            if ready:
                try:
                    sys.stdin.readline()
                except (EOFError, KeyboardInterrupt):
                    pass
                return
