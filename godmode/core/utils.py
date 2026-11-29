"""Shared helpers for GODMODE."""
import os
import shutil
import subprocess
from godmode.core.styles import FG_BRIGHT, FG_LIME, FG_RED, RESET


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
