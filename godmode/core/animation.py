"""Fast boot animation for GODMODE."""
import shutil
import sys
import time

from godmode.core import styles


# Per-letter delay: the whole word appears in ~0.25s — a stylistic flash,
# not a loading screen.
LETTER_DELAY = 0.03
FINAL_PAUSE = 0.12


def play_intro(word="GODMODE"):
    """Print the GODMODE word letter by letter, then clear the screen.

    Skips instantly when stdout is not a TTY or when the terminal cannot
    render ANSI codes. Never raises: the animation is cosmetic only.
    """
    if not sys.stdout.isatty():
        return
    try:
        cols, rows = shutil.get_terminal_size((80, 24))
        start_col = max(1, (cols - len(word)) // 2 + 1)
        row = max(1, rows // 2 - 4)
        sys.stdout.write(styles.clear())
        sys.stdout.flush()
        for i, ch in enumerate(word):
            sys.stdout.write(styles.move(row, start_col + i))
            sys.stdout.write(styles.BOLD + styles.FG_BRIGHT + ch + styles.RESET)
            sys.stdout.flush()
            time.sleep(LETTER_DELAY)
        time.sleep(FINAL_PAUSE)
        sys.stdout.write(styles.clear())
        sys.stdout.flush()
    except KeyboardInterrupt:
        # Ctrl+C during the intro simply skips the animation.
        try:
            sys.stdout.write(styles.clear())
            sys.stdout.flush()
        except Exception:
            pass
    except Exception:
        pass
