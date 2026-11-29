#!/usr/bin/env python3
"""Entry point for GODMODE."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from godmode.app import App


def main():
    try:
        app = App()
        app.run()
    except KeyboardInterrupt:
        print("\n\033[0mВыход.")
        sys.exit(0)


if __name__ == "__main__":
    main()
