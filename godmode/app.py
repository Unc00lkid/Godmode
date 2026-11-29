"""Main application loop and navigation for GODMODE."""
import sys
import os

from godmode.core.renderer import Renderer
from godmode.core import styles
from godmode.core.utils import term_size
from godmode.core import logger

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

    def run(self):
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

        # Two columns
        col_width = 36
        gap = max(4, r.width - 2 * col_width - 2)
        left_col = max(1, (r.width - 2 * col_width - gap) // 2 + 1)
        right_col = left_col + col_width + gap

        left_items = [("1", "SYSTEM"), ("2", "PROCESSES"), ("3", "PACKAGES"), ("4", "CLEANER")]
        right_items = [("5", "SERVICES"), ("6", "NETWORK"), ("7", "CONFIGURATION"), ("8", "TOOLS")]

        r.column_box(row + 1, left_col, col_width, "SYSTEM CONTROL", left_items)
        r.column_box(row + 1, right_col, col_width, "NETWORK & TOOLS", right_items)

        exit_row = row + 8
        r.message_box(exit_row, ["[0] Exit GODMODE"], width=24)

        if self.error_message:
            err_row = min(exit_row + 4, r.height - 1)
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
