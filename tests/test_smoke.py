"""Smoke tests for cross-platform pieces that run on any OS:
boot animation fallback and the utils layer."""
import io
import os
import sys
import unittest
import unittest.mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from godmode.core.animation import play_intro
from godmode.core.utils import format_bytes, wait_enter_timeout
from godmode.core import system as sysinfo


class TestAnimation(unittest.TestCase):
    def test_intro_skips_without_tty(self):
        # In the test runner stdout is not a TTY: must return instantly.
        self.assertIsNone(play_intro())


class TestUtils(unittest.TestCase):
    def test_format_bytes(self):
        self.assertEqual(format_bytes(0), "0.0 B")
        self.assertEqual(format_bytes(1024), "1.0 KB")
        self.assertEqual(format_bytes(-1), "N/A")

    def test_wait_enter_timeout_returns_on_timeout(self):
        # StringIO has no fileno(): select fails safely and we time out.
        with unittest.mock.patch("sys.stdin", new=io.StringIO("")):
            self.assertFalse(wait_enter_timeout(0.01))


class TestSystemInfoCrossPlatform(unittest.TestCase):
    """These must not crash regardless of the platform we run on."""

    def test_kernel(self):
        self.assertTrue(isinstance(sysinfo.kernel(), str))

    def test_hostname(self):
        self.assertTrue(isinstance(sysinfo.hostname(), str))

    def test_uptime(self):
        self.assertTrue(isinstance(sysinfo.uptime(), str))

    def test_cpu_count(self):
        self.assertTrue(sysinfo.cpu_count() > 0)

    def test_disk_usage_default(self):
        # Default path is platform-dependent ("/" vs "C:\\"): no exceptions.
        info = sysinfo.disk_usage()
        self.assertIsInstance(info, dict)


if __name__ == "__main__":
    unittest.main()
