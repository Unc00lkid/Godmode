"""Terminal rendering engine for GODMODE."""
import shutil
from godmode.core import styles


class Renderer:
    """Renders GODMODE screens with a cell-grid for exact layout control."""

    def __init__(self):
        self.width, self.height = shutil.get_terminal_size((80, 24))
        self.grid = []

    def refresh_size(self):
        self.width, self.height = shutil.get_terminal_size((80, 24))

    def clear(self):
        self.refresh_size()
        print(styles.clear(), end="")
        print(styles.hide_cursor(), end="")
        self.grid = [[(" ", "") for _ in range(self.width)] for _ in range(self.height)]

    def finalize(self):
        """Show cursor again (call before blocking input)."""
        print(styles.show_cursor(), end="")

    @staticmethod
    def _normalize_segments(segments):
        if isinstance(segments, str):
            return [(segments, "")]
        if isinstance(segments, tuple):
            return [segments]
        return segments

    @classmethod
    def _visible_len(cls, segments):
        segments = cls._normalize_segments(segments)
        return sum(len(text) for text, _ in segments)

    def put(self, row, col, segments):
        """Write styled text into the cell grid at 1-based row/col.

        segments may be a plain string, a single tuple (text, style_prefix),
        or a list of tuples. Overwrites overlapping cells.
        """
        if row < 1 or row > self.height:
            return
        if col < 1:
            col = 1
        segments = self._normalize_segments(segments)
        c = col - 1
        r = row - 1
        for text, style in segments:
            for ch in text:
                if c >= self.width:
                    break
                self.grid[r][c] = (ch, style)
                c += 1

    def put_centered(self, row, segments):
        visible = self._visible_len(segments)
        col = max(1, (self.width - visible) // 2 + 1)
        self.put(row, col, segments)

    def flush(self):
        """Render the cell grid to the terminal."""
        output = styles.clear()
        for r in range(self.height):
            row_out = ""
            current_style = ""
            for c in range(self.width):
                ch, style = self.grid[r][c]
                if style != current_style:
                    if current_style:
                        row_out += styles.RESET
                    row_out += style
                    current_style = style
                row_out += ch
            if current_style:
                row_out += styles.RESET
            output += row_out + "\n"
        if output.endswith("\n"):
            output = output[:-1]
        print(output, end="")
        print(styles.RESET, end="")

    # -- high-level widgets --

    def title(self, start_row=2):
        """Render the large pixel GODMODE title."""
        art = _title_art()
        for i, line in enumerate(art):
            self.put_centered(start_row + i, (line, styles.FG_BRIGHT))
        return start_row + len(art)

    def subtitle_frame(self, row, text):
        """Render a thin horizontal frame with centered text."""
        inner = max(len(text) + 4, 20)
        if inner > self.width - 4:
            inner = self.width - 4
        top = styles.TL + styles.H * (inner - 2) + styles.TR
        self.put_centered(row, (top, styles.FG_LIME))
        padded = " " + text[: inner - 4].center(inner - 4) + " "
        self.put_centered(
            row + 1,
            [(styles.V, styles.FG_LIME), (padded, styles.FG_BRIGHT), (styles.V, styles.FG_LIME)],
        )
        bot = styles.BL + styles.H * (inner - 2) + styles.BR
        self.put_centered(row + 2, (bot, styles.FG_LIME))
        return row + 3

    def column_box(self, row, col, width, title, items):
        """Render a titled list box. items is list of (number, label)."""
        inner = width - 2
        top = styles.TL + styles.H * inner + styles.TR
        self.put(row, col, (top, styles.FG_LIME))
        title_plain = title.center(inner)
        self.put(
            row + 1,
            col,
            [(styles.V, styles.FG_LIME), (title_plain, styles.FG_BRIGHT + styles.BOLD), (styles.V, styles.FG_LIME)],
        )
        sep = styles.L + styles.H * inner + styles.R
        self.put(row + 2, col, (sep, styles.FG_LIME))
        for idx, (num, label) in enumerate(items):
            text = f"{num}. {label}"
            text = text[:inner].ljust(inner)
            self.put(
                row + 3 + idx,
                col,
                [(styles.V, styles.FG_LIME), (text, styles.FG_BRIGHT), (styles.V, styles.FG_LIME)],
            )
        bottom = styles.BL + styles.H * inner + styles.BR
        self.put(row + 3 + len(items), col, (bottom, styles.FG_LIME))
        return row + 4 + len(items)

    def message_box(self, row, lines, width=50):
        """Render a simple message frame centered horizontally."""
        inner = width - 2
        top = styles.TL + styles.H * inner + styles.TR
        bot = styles.BL + styles.H * inner + styles.BR
        self.put_centered(row, (top, styles.FG_LIME))
        for i, line in enumerate(lines):
            line = line[:inner].ljust(inner)
            self.put_centered(
                row + 1 + i,
                [(styles.V, styles.FG_LIME), (line, styles.FG_BRIGHT), (styles.V, styles.FG_LIME)],
            )
        self.put_centered(row + 1 + len(lines), (bot, styles.FG_LIME))
        return row + 2 + len(lines)

    def bottom_prompt(self, prompt="Введите номер функции: "):
        """Position cursor at bottom line and show prompt."""
        row = self.height
        print(styles.move(row, 1), end="")
        print(styles.FG_BRIGHT + prompt + styles.RESET, end="", flush=True)

    def cathedral(self, top_row, bottom_row, left_area, right_area):
        """Draw symmetric gothic decorations on both sides of the layout.

        left_area / right_area are (x_start, x_end) 1-based inclusive column
        ranges reserved for decoration. The decoration automatically
        simplifies or disappears when there is not enough room.
        """
        height = bottom_row - top_row + 1
        if height < 5:
            return
        for area in (left_area, right_area):
            x_start, x_end = area
            side_width = x_end - x_start + 1
            if side_width < 3:
                continue
            art = cathedral_art(min(side_width, 11), height)
            if art is None:
                continue
            lines, rose = art
            art_w = len(lines[0])
            x = x_start + max(0, (side_width - art_w) // 2)
            for i, line in enumerate(lines):
                self.put(top_row + i, x, (line, styles.FG_GREEN))
            if rose:
                rr, rc = rose
                self.put(top_row + rr, x + rc, ("◦", styles.FG_LIME))


def _title_art():
    """Return the pixel/block GODMODE title."""
    return [
        "   ██████╗  ██████╗ ██████╗ ███╗   ███╗ ██████╗ ██████╗ ███████╗",
        "  ██╔════╝ ██╔═══██╗██╔══██╗████╗ ████║██╔═══██╗██╔══██╗██╔════╝",
        "  ██║  ███╗██║   ██║██║  ██║██╔████╔██║██║   ██║██║  ██║█████╗  ",
        "  ██║   ██║██║   ██║██║  ██║██║╚██╔╝██║██║   ██║██║  ██║██╔══╝  ",
        "  ╚██████╔╝╚██████╔╝██████╔╝██║ ╚═╝ ██║╚██████╔╝██████╔╝███████╗",
        "   ╚═════╝  ╚═════╝ ╚═════╝ ╚═╝     ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝",
    ]


def cathedral_art(width, height):
    """Generate a minimal gothic window as a list of line strings.

    Inspired by cathedral architecture: a thin pointed arch, a rose
    window, an inner lancet and a base. Degrades gracefully: a narrow
    arch for small widths, plain pillars for tiny areas, None when no
    decoration fits.

    Returns (lines, rose) where rose is the (row, col) of the rose
    window inside the art, or None when the art has no rose.
    Returns None when the area is too small for decoration.
    """
    if width < 3 or height < 5:
        return None

    # Too small for an arch: plain pillars.
    if width < 5 or height < 8:
        inner = width - 2
        lines = ["│" + " " * inner + "│" for _ in range(height - 1)]
        lines.append("└" + "─" * inner + "┘")
        return lines, None

    grid = [[" "] * width for _ in range(height)]
    c = width // 2
    rose = None

    if width >= 9:
        # Outer pointed arch.
        for i in range(4):
            grid[i][c - 1 - i] = "╱"
            grid[i][c + 1 + i] = "╲"
        if height >= 8:
            grid[2][c] = "◦"
            rose = (2, c)
        body_start = 4
    else:
        # Narrow simplified arch.
        grid[0][c - 1] = "╱"
        grid[0][c + 1] = "╲"
        grid[1][c - 1] = "╱"
        grid[1][c + 1] = "╲"
        body_start = 2

    body_end = height - 2  # last row is reserved for the base
    for r in range(body_start, body_end + 1):
        grid[r][0] = "│"
        grid[r][width - 1] = "│"

    # Inner lancet when there is enough room.
    if width >= 9 and height >= 11 and body_end - body_start >= 3:
        grid[body_start][c - 1] = "╱"
        grid[body_start][c + 1] = "╲"
        grid[body_start + 1][c - 2] = "╱"
        grid[body_start + 1][c + 2] = "╲"
        for r in range(body_start + 2, body_end + 1):
            grid[r][c - 2] = "│"
            grid[r][c + 2] = "│"

    grid[height - 1][0] = "└"
    grid[height - 1][width - 1] = "┘"
    for cc in range(1, width - 1):
        grid[height - 1][cc] = "─"

    return ["".join(row) for row in grid], rose
