"""Color and style definitions for GODMODE."""
import sys

# ANSI 256-color codes chosen for the bright neon/lime green look on black.
BLACK_BG = "\033[48;5;0m"
FG_BRIGHT = "\033[38;5;82m"   # neon green
FG_LIME = "\033[38;5;10m"     # lime green
FG_GREEN = "\033[38;5;2m"     # darker green (accents)
FG_WHITE = "\033[38;5;15m"
FG_YELLOW = "\033[38;5;11m"
FG_RED = "\033[38;5;9m"
FG_CYAN = "\033[38;5;14m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

# Thin box-drawing characters (compact old-school frames).
H = "─"
V = "│"
TL = "┌"
TR = "┐"
BL = "└"
BR = "┘"
T = "┬"
B = "┴"
L = "├"
R = "┤"
C = "┼"


def paint(text, color=FG_BRIGHT, bold=False):
    """Wrap text in ANSI color/bold codes."""
    prefix = ""
    if bold:
        prefix += BOLD
    prefix += color
    return f"{prefix}{text}{RESET}"


def clear():
    """Clear screen and move cursor to top-left."""
    return "\033[2J\033[H"


def move(row, col):
    """Move cursor to 1-based row/col."""
    return f"\033[{row};{col}H"


def hide_cursor():
    return "\033[?25l"


def show_cursor():
    return "\033[?25h"


def enable_ansi():
    """Enable ANSI escape processing on Windows 10+.

    Does nothing on other platforms. Returns True when the terminal can
    render ANSI sequences.
    """
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            new_mode = mode.value | 0x0004  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
            if kernel32.SetConsoleMode(handle, new_mode):
                return True
        return False
    except Exception:
        return False
