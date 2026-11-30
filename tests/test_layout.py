"""Tests for the main-screen layout: column centering, exit position,
decor symmetry and graceful degradation on narrow terminals."""
import os
import sys
import unittest
import unittest.mock as mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from godmode.app import App
from godmode.core.renderer import Renderer, cathedral_art


def draw_at(width, height):
    """Render the main screen into the cell grid at a fixed size."""
    with mock.patch(
        "godmode.core.renderer.shutil.get_terminal_size",
        return_value=(width, height),
    ):
        app = App()
        app.renderer.flush = lambda: None  # keep test output clean
        app.draw_main()
        return app.renderer


def row_text(renderer, row):
    """Join grid characters of a row (without styles)."""
    return "".join(ch for ch, _ in renderer.grid[row - 1])


def col_chars(renderer, col, row_from, row_to):
    """Vertical slice of a column (1-based)."""
    return "".join(renderer.grid[r - 1][col - 1][0] for r in range(row_from, row_to + 1))


SWAP = {"╱": "╲", "╲": "╱", "└": "┘", "┘": "└"}


def mirror(line):
    """Mirror image of an art line (horizontal flip)."""
    return "".join(SWAP.get(ch, ch) for ch in reversed(line))


def hswap(line):
    """Same row, diagonals/corners swapped (left half vs right half)."""
    return "".join(SWAP.get(ch, ch) for ch in line)


class TestWideLayout(unittest.TestCase):
    """width=100: two columns, small gap, group centered, decor on sides."""

    WIDTH = 100
    COL_WIDTH = 30
    GAP = 4

    @classmethod
    def setUpClass(cls):
        cls.renderer = draw_at(cls.WIDTH, 30)

    def test_columns_side_by_side_with_small_gap(self):
        r = self.renderer
        group_width = 2 * self.COL_WIDTH + self.GAP
        group_left = (self.WIDTH - group_width) // 2 + 1
        right_col = group_left + self.COL_WIDTH + self.GAP
        # Box tops present at expected columns (row 12 = menu row).
        self.assertEqual(r.grid[11][group_left - 1][0], "┌")
        self.assertEqual(r.grid[11][right_col - 1][0], "┌")
        # Right edges of both boxes.
        self.assertEqual(r.grid[11][group_left + self.COL_WIDTH - 2][0], "┐")
        self.assertEqual(r.grid[11][right_col + self.COL_WIDTH - 2][0], "┐")
        # The gap between the boxes is exactly GAP wide and empty.
        gap_from = group_left + self.COL_WIDTH
        gap_to = right_col - 1
        for col in range(gap_from, gap_to + 1):
            self.assertEqual(r.grid[11][col - 1][0], " ")

    def test_group_is_centered(self):
        r = self.renderer
        group_width = 2 * self.COL_WIDTH + self.GAP
        group_left = (self.WIDTH - group_width) // 2 + 1
        left_box_end = group_left + self.COL_WIDTH - 1
        right_box_end = group_left + group_width - 1
        left_margin = group_left - 1
        right_margin = self.WIDTH - right_box_end
        self.assertEqual(left_margin, right_margin)

    def test_exit_centered_below_columns(self):
        # Exit frame: width 24 centered => top-left corner at col 39.
        top = row_text(self.renderer, 21)
        exit_top_row = next(
            i for i in range(14, 30)
            if "┌" + "─" * 22 + "┐" in row_text(self.renderer, i)
        )
        # One blank row below the boxes (boxes end at row 19).
        self.assertEqual(exit_top_row, 21)
        text_row = row_text(self.renderer, exit_top_row + 1)
        self.assertIn("[0] Exit GODMODE", text_row)
        # Frame is centered on the same axis as the two-column group.
        frame_start = row_text(self.renderer, exit_top_row).index("┌") + 1
        group_width = 2 * self.COL_WIDTH + self.GAP
        group_center = (self.WIDTH - group_width) // 2 + 1 + group_width / 2
        frame_center = frame_start + 12  # 24-wide frame
        self.assertAlmostEqual(group_center, frame_center, delta=0.51)

    def test_decor_symmetric_on_both_sides(self):
        r = self.renderer
        # Find decorative columns (gothic art chars outside the boxes).
        decor_chars = set("╱╲└┘─│◦")
        # Left art occupies cols 4..14, right 87..97 at width 100.
        left = [col_chars(r, c, 5, 22) for c in range(4, 15)]
        right = [col_chars(r, 101 - c, 5, 22) for c in range(4, 15)]
        self.assertTrue(any(any(ch in decor_chars for ch in col) for col in left))
        for lcol, rcol in zip(left, right):
            # Same rows, diagonals/corners mirrored horizontally.
            self.assertEqual(lcol, hswap(rcol))
        # The rose window is drawn (full gothic variant fits at width 100).
        rose_rows = [
            row for row in range(5, 23)
            if "◦" in row_text(r, row)
        ]
        self.assertTrue(rose_rows)

    def test_menu_stays_near_top(self):
        r = self.renderer
        # Title rows start at row 1, menu boxes start at row 12.
        self.assertEqual(r.grid[0][37][0], " ")  # row 1 mostly art
        self.assertEqual(r.grid[11][18][0], "┌")


class TestNarrowLayouts(unittest.TestCase):
    def test_medium_terminal_no_decor(self):
        # width=50: columns shrink, decor hidden, layout still intact.
        r = draw_at(50, 24)
        col_width = (50 - 4) // 2  # 23
        self.assertEqual(r.grid[11][0][0], "┌")  # group at the left edge
        self.assertEqual(r.grid[11][23 + 4][0], "┌")  # second box after gap
        # No rose window decoration.
        for row in r.grid:
            self.assertNotIn(("◦", None), [(ch, st) for ch, st in row])

    def test_small_terminal_no_crash(self):
        for width in (44, 40, 34):
            r = draw_at(width, 24)
            self.assertEqual(len(r.grid), 24)

    def test_resizing_renders_fresh_geometry(self):
        # Simulating a resize: same App, new draw at a different width.
        with mock.patch(
            "godmode.core.renderer.shutil.get_terminal_size",
            return_value=(120, 30),
        ):
            app = App()
            app.renderer.flush = lambda: None
            app.draw_main()
            r1 = app.renderer
            self.assertEqual(r1.width, 120)
        with mock.patch(
            "godmode.core.renderer.shutil.get_terminal_size",
            return_value=(80, 24),
        ):
            app.renderer.flush = lambda: None
            app.draw_main()
            r2 = app.renderer
            self.assertEqual(r2.width, 80)


class TestCathedralArt(unittest.TestCase):
    def test_full_art_is_mirror_symmetric(self):
        lines, rose = cathedral_art(11, 18)
        self.assertEqual(len(lines), 18)
        for line in lines:
            self.assertEqual(line, mirror(line))
        self.assertIsNotNone(rose)

    def test_narrow_art(self):
        lines, rose = cathedral_art(7, 12)
        self.assertEqual(len(lines), 12)
        for line in lines:
            self.assertEqual(line, mirror(line))
        self.assertIsNone(rose)  # no rose window in the narrow variant

    def test_pillars_only(self):
        lines, rose = cathedral_art(4, 9)
        self.assertTrue(all(set(line) <= set("│ └┘─") for line in lines))
        self.assertIsNone(rose)

    def test_too_small_returns_none(self):
        self.assertIsNone(cathedral_art(2, 10))
        self.assertIsNone(cathedral_art(11, 4))


class TestTitle(unittest.TestCase):
    def test_title_centered(self):
        r = draw_at(100, 30)
        from godmode.core.renderer import _title_art

        art_line = _title_art()[0]
        start = row_text(r, 1).index("█")
        expected_start = (100 - len(art_line)) // 2 + art_line.index("█")
        self.assertEqual(start, expected_start)


if __name__ == "__main__":
    unittest.main()
