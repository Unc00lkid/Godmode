"""TOOLS module for GODMODE."""
import os
import secrets
import shutil
import string
import subprocess
import time
from datetime import datetime

from godmode.modules.base import BaseModule
from godmode.core import styles
from godmode.core.utils import confirm, prompt_line, run, format_bytes
from godmode.core import system as sysinfo
from godmode.core import security
from godmode.core.platform import Platform


class ToolsModule(BaseModule):
    name = "TOOLS"
    menu_items = [
        ("1", "Генератор паролей"),
        ("2", "Калькулятор"),
        ("3", "Конвертер единиц"),
        ("4", "Таймер"),
        ("5", "Поиск файлов"),
        ("6", "Поиск больших файлов"),
        ("7", "DNS проверка"),
        ("8", "Проверка портов"),
        ("9", "Быстрый запуск"),
        ("10", "Экспорт системной информации"),
    ]

    def handle(self, choice):
        actions = {
            "1": self.password_gen,
            "2": self.calculator,
            "3": self.unit_converter,
            "4": self.timer,
            "5": self.file_search,
            "6": self.large_files,
            "7": self.dns_check,
            "8": self.port_check,
            "9": self.quick_launch,
            "10": self.export_info,
        }
        action = actions.get(choice)
        if action:
            action()
        else:
            self.error("Неверный выбор.")

    def password_gen(self):
        length_str = prompt_line("Длина пароля [16]: ") or "16"
        try:
            length = int(length_str)
        except ValueError:
            self.error("Некорректная длина.")
            self.wait()
            return
        if not 8 <= length <= 256:
            self.error("Длина пароля должна быть от 8 до 256 символов.")
            self.wait()
            return
        chars = string.ascii_letters + string.digits + string.punctuation
        pwd = "".join(secrets.choice(chars) for _ in range(length))
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, ("Сгенерированный пароль:", styles.FG_LIME))
        self.renderer.put_centered(14, (pwd, styles.FG_BRIGHT))
        self.renderer.flush()
        self.wait()

    def calculator(self):
        expr = prompt_line("Введи выражение: ")
        if not expr:
            return
        try:
            result = security.safe_eval(expr)
        except Exception as e:
            self.error(f"Ошибка: {e}")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, (f"Результат: {result}", styles.FG_BRIGHT))
        self.renderer.flush()
        self.wait()

    def unit_converter(self):
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, ("1. GB -> MB    2. MB -> GB    3. C -> F    4. F -> C", styles.FG_BRIGHT))
        self.renderer.put_centered(14, ("0. Назад", styles.FG_LIME))
        self.renderer.flush()
        self.renderer.bottom_prompt("Выбор: ")
        self.renderer.finalize()
        try:
            sub = input("").strip()
        except (EOFError, KeyboardInterrupt):
            return
        val_str = prompt_line("Значение: ")
        try:
            val = float(val_str)
        except (ValueError, TypeError):
            self.error("Некорректное значение.")
            self.wait()
            return
        result = None
        label = ""
        if sub == "1":
            result = val * 1024
            label = "MB"
        elif sub == "2":
            result = val / 1024
            label = "GB"
        elif sub == "3":
            result = val * 9 / 5 + 32
            label = "°F"
        elif sub == "4":
            result = (val - 32) * 5 / 9
            label = "°C"
        if result is not None:
            self.renderer.clear()
            self.draw_header()
            self.renderer.put_centered(12, (f"Результат: {result:.2f} {label}", styles.FG_BRIGHT))
            self.renderer.flush()
            self.wait()

    def timer(self):
        seconds_str = prompt_line("Секунды: ")
        try:
            seconds = int(seconds_str)
        except (ValueError, TypeError):
            self.error("Некорректное значение.")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, (f"Таймер на {seconds} сек...", styles.FG_YELLOW))
        self.renderer.flush()
        time.sleep(seconds)
        self.renderer.put_centered(14, ("Время вышло!", styles.FG_RED))
        self.renderer.flush()
        self.wait()

    def file_search(self):
        name = prompt_line("Имя файла (можно часть): ")
        if not name:
            return
        raw_path = prompt_line("Где искать [/home]: ") or os.path.expanduser("~")
        path = security.sanitize_path(raw_path)
        if not path or not os.path.exists(path):
            self.error("Некорректный или несуществующий путь.")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, (f"Поиск {name} в {path}...", styles.FG_YELLOW))
        self.renderer.flush()
        found = []
        try:
            for root, dirs, files in os.walk(path):
                # skip hidden dirs
                dirs[:] = [d for d in dirs if not d.startswith(".")]
                for f in files:
                    if name.lower() in f.lower():
                        found.append(os.path.join(root, f))
                    if len(found) >= 50:
                        break
                if len(found) >= 50:
                    break
        except Exception as e:
            self.error(f"Ошибка: {e}")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        lines = [f"Найдено (до 50):", ""] + found[: self.height - 10]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def large_files(self):
        raw_path = prompt_line("Путь [/home]: ") or os.path.expanduser("~")
        path = security.sanitize_path(raw_path)
        if not path or not os.path.exists(path):
            self.error("Некорректный или несуществующий путь.")
            self.wait()
            return
        size_str = prompt_line("Минимум МБ [100]: ") or "100"
        try:
            min_mb = int(size_str)
        except ValueError:
            self.error("Некорректный размер.")
            self.wait()
            return
        min_bytes = min_mb * 1024 * 1024
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, (f"Поиск файлов > {min_mb} МБ...", styles.FG_YELLOW))
        self.renderer.flush()
        found = []
        try:
            for root, _, files in os.walk(path):
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        if os.path.getsize(fp) >= min_bytes:
                            found.append(f"{format_bytes(os.path.getsize(fp))}  {fp}")
                    except OSError:
                        pass
                    if len(found) >= 50:
                        break
                if len(found) >= 50:
                    break
        except Exception as e:
            self.error(f"Ошибка: {e}")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        lines = [f"Большие файлы (>{min_mb} МБ):", ""] + found[: self.height - 10]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def dns_check(self):
        host = prompt_line("Домен: ") or "archlinux.org"
        host = security.sanitize_host(host)
        if not host:
            self.error("Некорректный домен.")
            self.wait()
            return
        res = run(["nslookup", host], timeout=30)
        self.renderer.clear()
        self.draw_header()
        lines = (res.stdout + "\n" + res.stderr).splitlines()[: self.height - 8]
        self.put_lines(12, lines)
        self.renderer.flush()
        self.wait()

    def port_check(self):
        host = prompt_line("Хост: ") or "127.0.0.1"
        host = security.sanitize_host(host)
        if not host:
            self.error("Некорректный хост.")
            self.wait()
            return
        port = prompt_line("Порт: ")
        if not port or not port.isdigit():
            self.error("Некорректный порт.")
            self.wait()
            return
        self.renderer.clear()
        self.draw_header()
        self.renderer.put_centered(12, (f"Проверка {host}:{port}...", styles.FG_YELLOW))
        self.renderer.flush()
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(3)
            result = sock.connect_ex((host, int(port)))
            sock.close()
            status = "открыт" if result == 0 else "закрыт/недоступен"
            self.renderer.put_centered(14, (f"Порт {port} на {host}: {status}", styles.FG_BRIGHT))
        except Exception as e:
            self.renderer.put_centered(14, (f"Ошибка: {e}", styles.FG_RED))
        self.renderer.flush()
        self.wait()

    def quick_launch(self):
        app = prompt_line("Команда для запуска: ")
        if not app:
            return
        if confirm(f"Запустить '{app}'?"):
            try:
                args = security.split_editor(app)
                if not args:
                    raise ValueError("Не удалось разобрать команду")
                subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.error("Запущено.")
            except Exception as e:
                self.error(f"Ошибка: {e}")
            self.wait()

    def export_info(self):
        data = []
        mem = sysinfo.memory_info()
        disk = sysinfo.disk_usage("/")
        data.append(f"Host: {sysinfo.hostname()}")
        data.append(f"Kernel: {sysinfo.kernel()}")
        data.append(f"Uptime: {sysinfo.uptime()}")
        data.append(f"CPU: {sysinfo.cpu_model()}")
        data.append(f"RAM: {format_bytes(mem.get('used', 0))} / {format_bytes(mem.get('total', 0))}")
        data.append(f"Disk /: {format_bytes(disk.get('used', 0))} / {format_bytes(disk.get('total', 0))}")
        data.append(f"GPU: {', '.join(sysinfo.gpu_info())}")
        text = "\n".join(data)
        path = os.path.expanduser("~/godmode_system_info.txt")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text + "\n")
            self.error(f"Сохранено: {path}")
        except Exception as e:
            self.error(f"Ошибка: {e}")
        self.wait()
