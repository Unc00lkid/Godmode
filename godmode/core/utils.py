"""Shared helpers for GODMODE."""
import shutil
import subprocess
import sys
from godmode.core.styles import FG_BRIGHT, FG_LIME, RESET


def term_size():
    """Return (columns, lines) of the terminal."""
    return shutil.get_terminal_size((80, 24))


def center(text, width):
    """Center a single-line string within width."""
    return text.center(width)


def run(cmd, check=False, capture=True, shell=False, timeout=30):
    """Run a command via subprocess safely (argument list preferred)."""
    try:
        result = subprocess.run(
            cmd,
            shell=shell,
            capture_output=capture,
            text=True,
            check=check,
            timeout=timeout,
        )
        return result
    except FileNotFoundError:
        return subprocess.CompletedProcess(cmd, returncode=127, stdout="", stderr="Command not found")
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, returncode=124, stdout="", stderr="Timeout")
    except Exception as e:
        return subprocess.CompletedProcess(cmd, returncode=1, stdout="", stderr=str(e))


def which(program):
    """Check whether a program exists on PATH."""
    return shutil.which(program)


def elevate(cmd):
    """Return a command list that runs cmd with elevated privileges.

    On Linux/macOS this prepends sudo (interactive password prompt).
    On Windows the command is returned unchanged — Windows tools report
    access problems themselves and the UI explains that an elevated
    terminal is required.
    """
    cmd = list(cmd)
    if sys.platform == "win32":
        return cmd
    if which("sudo"):
        return ["sudo"] + cmd
    return cmd


def run_interactive(cmd):
    """Run a command with the inherited terminal (for sudo prompts, TUIs).

    Returns a CompletedProcess with empty streams; status code is real.
    """
    try:
        result = subprocess.run(list(cmd))
        return subprocess.CompletedProcess(list(cmd), result.returncode, "", "")
    except FileNotFoundError:
        return subprocess.CompletedProcess(list(cmd), 127, "", "Command not found")
    except Exception as e:
        return subprocess.CompletedProcess(list(cmd), 1, "", str(e))


def powershell(script):
    """Build a safe argument list that runs a PowerShell command."""
    return ["powershell", "-NoProfile", "-Command", script]


def wait_enter_timeout(timeout):
    """Wait until Enter is pressed or the timeout (seconds) expires.

    Cross-platform: uses select() on POSIX and msvcrt on Windows.
    Returns True when input arrived, False on timeout or error.
    """
    if sys.platform == "win32":
        try:
            import msvcrt
            import time
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if msvcrt.kbhit():
                    msvcrt.getch()
                    return True
                time.sleep(0.1)
            return False
        except Exception:
            return False
    try:
        import select
        import sys as _sys
        ready, _, _ = select.select([_sys.stdin], [], [], timeout)
        if ready:
            _sys.stdin.readline()
            return True
    except Exception:
        pass
    return False


def confirm(prompt):
    """Ask yes/no confirmation. Returns True for yes."""
    while True:
        try:
            answer = input(f"{FG_LIME}{prompt} [y/N]: {RESET}").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return False
        if answer in ("y", "yes", "д", "да"):
            return True
        if answer in ("", "n", "no", "н", "нет"):
            return False


def prompt_line(prompt, default=None):
    """Read a line of input with optional default."""
    try:
        text = input(f"{FG_BRIGHT}{prompt}{RESET}").strip()
    except (EOFError, KeyboardInterrupt):
        return None
    if not text and default is not None:
        return default
    return text


def format_bytes(n):
    """Convert bytes to human-readable string."""
    if n < 0:
        return "N/A"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"
