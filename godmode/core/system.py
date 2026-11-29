"""System information helpers for GODMODE."""
import os
import re
import shutil
import subprocess
from godmode.core.utils import run, format_bytes


def has_psutil():
    try:
        import psutil
        return True
    except ImportError:
        return False


def cpu_model():
    try:
        with open("/proc/cpuinfo", "r") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return "N/A"


def cpu_count():
    try:
        return os.cpu_count() or "N/A"
    except Exception:
        return "N/A"


def kernel():
    return os.uname().release


def uptime():
    try:
        with open("/proc/uptime", "r") as f:
            seconds = float(f.readline().split()[0])
        days, rem = divmod(int(seconds), 86400)
        hours, rem = divmod(rem, 3600)
        minutes, _ = divmod(rem, 60)
        parts = []
        if days:
            parts.append(f"{days}d")
        if hours:
            parts.append(f"{hours}h")
        parts.append(f"{minutes}m")
        return " ".join(parts)
    except Exception:
        return "N/A"


def load_average():
    try:
        with open("/proc/loadavg", "r") as f:
            vals = f.read().split()
        return f"{vals[0]} {vals[1]} {vals[2]}"
    except Exception:
        return "N/A"


def memory_info():
    try:
        with open("/proc/meminfo", "r") as f:
            data = f.read()
        total = int(re.search(r"MemTotal:\s+(\d+)", data).group(1)) * 1024
        free = int(re.search(r"MemFree:\s+(\d+)", data).group(1)) * 1024
        available = int(re.search(r"MemAvailable:\s+(\d+)", data).group(1)) * 1024
        buffers = int(re.search(r"Buffers:\s+(\d+)", data).group(1)) * 1024
        cached = int(re.search(r"Cached:\s+(\d+)", data).group(1)) * 1024
        used = total - available
        return {
            "total": total,
            "used": used,
            "available": available,
            "percent": round(used / total * 100, 1) if total else 0,
        }
    except Exception:
        return {}


def swap_info():
    try:
        with open("/proc/meminfo", "r") as f:
            data = f.read()
        total = int(re.search(r"SwapTotal:\s+(\d+)", data).group(1)) * 1024
        free = int(re.search(r"SwapFree:\s+(\d+)", data).group(1)) * 1024
        used = total - free
        return {
            "total": total,
            "used": used,
            "percent": round(used / total * 100, 1) if total else 0,
        }
    except Exception:
        return {}


def cpu_percent_per_core():
    if has_psutil():
        import psutil
        try:
            return psutil.cpu_percent(interval=0.5, percpu=True)
        except Exception:
            pass
    return []


def cpu_percent():
    if has_psutil():
        import psutil
        try:
            return psutil.cpu_percent(interval=0.5)
        except Exception:
            pass
    try:
        with open("/proc/stat", "r") as f:
            line = f.readline()
        vals = list(map(int, line.split()[1:5]))
        idle = vals[3]
        total = sum(vals)
        return round((1 - idle / total) * 100, 1)
    except Exception:
        return "N/A"


def disk_usage(path="/"):
    try:
        st = shutil.disk_usage(path)
        return {
            "total": st.total,
            "used": st.used,
            "free": st.free,
            "percent": round(st.used / st.total * 100, 1) if st.total else 0,
        }
    except Exception:
        return {}


def disk_partitions():
    if has_psutil():
        import psutil
        try:
            parts = []
            for p in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(p.mountpoint)
                    parts.append({
                        "device": p.device,
                        "mountpoint": p.mountpoint,
                        "fstype": p.fstype,
                        "total": usage.total,
                        "used": usage.used,
                        "free": usage.free,
                        "percent": round(usage.used / usage.total * 100, 1) if usage.total else 0,
                    })
                except Exception:
                    pass
            return parts
        except Exception:
            pass
    return []


def temperatures():
    if has_psutil():
        import psutil
        try:
            temps = psutil.sensors_temperatures()
            result = []
            for name, entries in temps.items():
                for e in entries:
                    result.append(f"{name}: {e.current:.1f}°C")
            return result
        except Exception:
            pass
    return []


def gpu_info():
    """Try to detect GPU info via lspci/lshw."""
    gpus = []
    res = run(["lspci"], capture=True)
    if res.returncode == 0:
        for line in res.stdout.splitlines():
            if "VGA" in line or "3D" in line or "Display" in line:
                gpus.append(line.split(":", 2)[-1].strip())
    if not gpus:
        res = run(["lshw", "-C", "display"], capture=True)
        if res.returncode == 0:
            product = None
            for line in res.stdout.splitlines():
                if "product:" in line:
                    product = line.split(":", 1)[1].strip()
                    gpus.append(product)
    return gpus or ["N/A"]


def hostname():
    return os.uname().nodename
