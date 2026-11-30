"""Simple file logger for GODMODE."""
import datetime
import os
import sys


def _log_dir():
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "godmode", "logs")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Logs/godmode")
    return os.path.expanduser("~/.local/state/godmode")


LOG_DIR = _log_dir()
LOG_FILE = os.path.join(LOG_DIR, "godmode.log")


def _ensure_dir():
    os.makedirs(LOG_DIR, exist_ok=True)


def log(message):
    _ensure_dir()
    timestamp = datetime.datetime.now().isoformat()
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{timestamp}  {message}\n")
    except Exception:
        pass


def log_error(message):
    log(f"ERROR: {message}")


def log_action(action):
    log(f"ACTION: {action}")
