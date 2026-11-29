"""Base class for all GODMODE modules."""
from godmode.core.renderer import Renderer
from godmode.core import styles
from godmode.core.utils import term_size


class BaseModule:
    name = "MODULE"
    menu_items = []  # list of (key, label) for the module submenu

    def __init__(self, renderer: Renderer):
        self.renderer = renderer
        self.width, self.height = term_size()

    def run(self):
        """Main loop of the module. Override only if needed."""
        while True:
            self.draw()
            self.renderer.bottom_prompt("Выбор: ")
            self.renderer.finalize()
            try:
                choice = input("").strip()
            except (EOFError, KeyboardInterrupt):
                return
            if choice == "0":
                return
            self.handle(choice)

    def draw(self):
        """Render module screen. Override in subclasses for content."""
        self.renderer.clear()
        self.draw_header()
        self.draw_menu()
        self.renderer.flush()

    def draw_header(self):
        """Draw the module header with GODMODE title and module name."""
        self.renderer.title(start_row=1)
        self.renderer.subtitle_frame(8, f"<< {self.name} >>")

    def draw_menu(self):
        """Draw the module action menu if defined."""
        if not self.menu_items:
            return
        start_row = 12
        for idx, (key, label) in enumerate(self.menu_items):
            text = f"{key}. {label}"
            self.renderer.put_centered(start_row + idx, (text, styles.FG_BRIGHT))
        self.renderer.put_centered(start_row + len(self.menu_items) + 1, ("0. Назад", styles.FG_LIME))

    def handle(self, choice):
        """Handle user input. Override in subclasses."""
        pass

    def wait(self):
        """Pause until Enter."""
        self.renderer.put_centered(self.height - 1, f"{styles.FG_LIME}Нажми Enter, чтобы продолжить...{styles.RESET}")
        self.renderer.flush()
        try:
            input()
        except (EOFError, KeyboardInterrupt):
            pass

    def error(self, text):
        self.renderer.put_centered(self.height - 2, f"{styles.FG_RED}{text}{styles.RESET}")
        self.renderer.flush()

    def content_area(self, start_row=12, end_row=None):
        """Return (start_row, end_row) for module-specific content."""
        if end_row is None:
            end_row = self.height - 2
        return start_row, end_row

    def put_lines(self, start_row, lines, color=styles.FG_BRIGHT):
        """Helper to place multiple lines of content."""
        for i, line in enumerate(lines):
            self.renderer.put(start_row + i, 2, (str(line)[: self.width - 3], color))
