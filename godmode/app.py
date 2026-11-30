"""Main application loop and navigation for GODMODE."""
from godmode.core.renderer import Renderer
from godmode.core import styles
from godmode.core import logger
from godmode.core.animation import play_intro
from godmode.core.platform import Platform

# Module registry
from godmode.modules import system, processes, packages, cleaner, services, network, config, tools


MODULES = {
    "1": ("SYSTEM", system.SystemModule),
    "2": ("PROCESSES", processes.ProcessesModule),
    "3": ("PACKAGES", packages.PackagesModule),
    "4": ("CLEANER", cleaner.CleanerModule),
    "5": ("SERVICES", services.ServicesModule),
    "6": ("NETWORK", network.NetworkModule),
    "7": ("CONFIGURATION", config.ConfigModule),
    "8": ("TOOLS", tools.ToolsModule),
}


class App:
    def __init__(self):
        self.renderer = Renderer()
        self.running = True
        self.error_message = None
        self.platform = Platform()

    def run(self):
        play_intro()
        while self.running:
            self.draw_main()
            self.renderer.finalize()
            self.renderer.bottom_prompt()
            try:
                choice = input("").strip()
            except (EOFError, KeyboardInterrupt):
                self.running = False
                break
            self.handle_choice(choice)
        self.clear_to_black()

    def draw_main(self):
        self.renderer.clear()
        r = self.renderer
        r.title(start_row=1)
        subtitle = "made by @meitler | You're looking at me, aren't you?"
        row = r.subtitle_frame(8, subtitle)

        # Two columns side by side with a small gap; the whole group is
        # centered horizontally relative to the terminal.
        gap = 4
        col_width = 30
        if r.width < 2 * col_width + gap:
            col_width = max(20, (r.width - gap) // 2)
        group_width = 2 * col_width + gap
        group_left = max(1, (r.width - group_width) // 2 + 1)
        right_col = group_left + col_width + gap

        left_items = [("1", "SYSTEM"), ("2", "PROCESSES"), ("3", "PACKAGES"), ("4", "CLEANER")]
        right_items = [("5", "SERVICES"), ("6", "NETWORK"), ("7", "CONFIGURATION"), ("8", "TOOLS")]

        menu_row = row + 1
        r.column_box(menu_row, group_left, col_width, "SYSTEM CONTROL", left_items)
        r.column_box(menu_row, right_col, col_width, "NETWORK & TOOLS", right_items)

        # Exit sits a little below the columns, centered between them.
        box_rows = 4 + max(len(left_items), len(right_items))
        exit_row = menu_row + box_rows + 1
        r.message_box(exit_row, ["[0] Exit GODMODE"], width=24)

        # Detected platform line (adaptive feedback for the user).
        platform_row = exit_row + 3
        if platform_row <= r.height - 2:
            r.put_centered(platform_row, (f"· {self.platform.pretty()} ·", styles.FG_GREEN))

        # Cathedral decorations in the free space on both sides.
        decor_top = 5
        decor_bottom = exit_row + 1
        left_area = (2, group_left - 2)
        right_area = (right_col + col_width + 2, r.width - 1)
        r.cathedral(decor_top, decor_bottom, left_area, right_area)

        if self.error_message:
            err_row = min(exit_row + 5, r.height - 1)
            if err_row == platform_row:
                err_row -= 1
            r.put_centered(err_row, (self.error_message, styles.FG_RED))
            self.error_message = None

        r.flush()

    def handle_choice(self, choice):
        if choice == "0":
            self.running = False
            return
        if choice in MODULES:
            name, cls = MODULES[choice]
            try:
                module = cls(self.renderer)
                module.run()
            except Exception as e:
                logger.log_error(f"Module {name} error: {e}")
                self.error_message = f"Ошибка в модуле {name}: {e}"
            return
        self.error_message = "Неверный выбор. Введите число 0-8."

    def clear_to_black(self):
        print(styles.RESET + styles.clear(), end="")
