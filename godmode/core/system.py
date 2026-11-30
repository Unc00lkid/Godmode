"""System information helpers for GODMODE.

Linux reads /proc directly when possible; every function also has
cross-platform fallbacks (psutil, sysctl on macOS, PowerShell on Windows)
so the SYSTEM module works everywhere.
"""
import os
import platform
import re
import shutil

from godmode.core.utils import run


def has_psutil():
    try:
        import psutil
        return True
    except ImportError:
        return False


def _is_windows():
    return platform.system().lower() == "windows"


def _is_macos():
    return platform.system().lower() == "darwin"


def cpu_model():
    # Linux: /proc/cpuinfo
    try:
        with open("/proc/cpuinfo", "r") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except Exception:
        pass
    # macOS: sysctl
    if _is_macos():
        res = run(["sysctl", "-n", "machdep.cpu.brand_string"], timeout=10)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    # Windows: CIM query via PowerShell
    if _is_windows():
        res = run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Processor).Name"],
            timeout=30,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    fallback = platform.processor()
    return fallback or "N/A"


def cpu_count():
    try:
        return os.cpu_count() or "N/A"
    except Exception:
        return "N/A"


def kernel():
    """OS/kernel version, cross-platform."""
    try:
        return os.uname().release
    except AttributeError:
        # Windows has no os.uname
        try:
            return f"{platform.system()} {platform.release()} (build {platform.version()})"
        except Exception:
            return "N/A"


def hostname():
    try:
        return os.uname().nodename
    except AttributeError:
        return platform.node() or "N/A"


def uptime():
    # Linux: /proc/uptime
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
        pass
    # Cross-platform: psutil boot time
    if has_psutil():
        import psutil
        try:
            seconds = int(psutil.boot_time())
            elapsed = max(0, int(psutil.time()) - seconds)
            days, rem = divmod(elapsed, 86400)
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
            pass
    return "N/A"


def load_average():
    # Linux: /proc/loadavg
    try:
        with open("/proc/loadavg", "r") as f:
            vals = f.read().split()
        return f"{vals[0]} {vals[1]} {vals[2]}"
    except Exception:
        pass
    # macOS / other Unix: os.getloadavg (not available on Windows)
    try:
        lv = os.getloadavg()
        return f"{lv[0]:.2f} {lv[1]:.2f} {lv[2]:.2f}"
    except (AttributeError, OSError):
        pass
    return "N/A"


def memory_info():
    # Linux: /proc/meminfo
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
        pass
    # Cross-platform: psutil
    if has_psutil():
        import psutil
        try:
            mem = psutil.virtual_memory()
            return {
                "total": mem.total,
                "used": mem.used,
                "available": mem.available,
                "percent": mem.percent,
            }
        except Exception:
            pass
    return {}


def swap_info():
    # Linux: /proc/meminfo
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
        pass
    if has_psutil():
        import psutil
        try:
            swap = psutil.swap_memory()
            return {
                "total": swap.total,
                "used": swap.used,
                "percent": swap.percent,
            }
        except Exception:
            pass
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


def disk_usage(path=None):
    """Disk usage for path (root of the user's home drive by default)."""
    if path is None:
        path = "C:\\" if _is_windows() else "/"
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
    """Detect GPU info via lspci/lshw (Linux), PowerShell (Windows) or system_profiler (macOS)."""
    gpus = []
    res = run(["lspci"], capture=True, timeout=15)
    if res.returncode == 0:
        for line in res.stdout.splitlines():
            if "VGA" in line or "3D" in line or "Display" in line:
                gpus.append(line.split(":", 2)[-1].strip())
    if not gpus:
        res = run(["lshw", "-C", "display"], capture=True, timeout=15)
        if res.returncode == 0:
            product = None
            for line in res.stdout.splitlines():
                if "product:" in line:
                    product = line.split(":", 1)[1].strip()
                    gpus.append(product)
    if not gpus and _is_windows():
        res = run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_VideoController).Name"],
            timeout=30,
        )
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                if line.strip():
                    gpus.append(line.strip())
    if not gpus and _is_macos():
        res = run(["system_profiler", "SPDisplaysDataType"], capture=True, timeout=30)
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                if "Chipset" in line or "Model" in line:
                    gpus.append(line.strip())
    return gpus or ["N/A"]
