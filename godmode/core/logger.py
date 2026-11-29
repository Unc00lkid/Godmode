"""Simple file logger for GODMODE."""
import os
import datetime


LOG_DIR = os.path.expanduser("~/.local/state/godmode")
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
