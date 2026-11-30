"""Tests for input validation, safe execution and the safe calculator."""
import os
import sys
import unittest
import unittest.mock as mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from godmode.core import security
from godmode.core.utils import elevate, powershell


class TestSanitizers(unittest.TestCase):
    def test_package_names(self):
        self.assertEqual(security.sanitize_package_name("firefox"), "firefox")
        self.assertEqual(security.sanitize_package_name(" python-pip "), "python-pip")
        self.assertIsNone(security.sanitize_package_name(""))
        self.assertIsNone(security.sanitize_package_name("-Syu"))  # option injection
        self.assertIsNone(security.sanitize_package_name("pkg; rm -rf /"))
        self.assertIsNone(security.sanitize_package_name("$(whoami)"))
        self.assertIsNone(security.sanitize_package_name("a`b`c"))
        self.assertIsNone(security.sanitize_package_name(None))

    def test_service_names(self):
        self.assertEqual(security.sanitize_service_name("sshd.service"), "sshd.service")
        self.assertIsNone(security.sanitize_service_name("'; Stop-Computer"))
        self.assertIsNone(security.sanitize_service_name("a b c"))

    def test_paths(self):
        home = os.path.expanduser("~")
        self.assertEqual(
            security.sanitize_path("~/notes.txt"),
            os.path.join(home, "notes.txt"),
        )
        self.assertIsNone(security.sanitize_path("~/a; rm"))
        self.assertIsNone(security.sanitize_path(None))
        # Trailing newlines are neutralized by strip() before validation.
        self.assertEqual(security.sanitize_path("~/notes.txt\n"), os.path.join(home, "notes.txt"))

    def test_hosts(self):
        self.assertEqual(security.sanitize_host("archlinux.org"), "archlinux.org")
        self.assertEqual(security.sanitize_host("8.8.8.8"), "8.8.8.8")
        self.assertIsNone(security.sanitize_host("host; ping evil"))
        self.assertIsNone(security.sanitize_host("-v"))  # option injection

    def test_split_editor(self):
        self.assertEqual(security.split_editor("nano -w"), ["nano", "-w"])
        self.assertIsNone(security.split_editor(""))
        self.assertIsNone(security.split_editor("'; rm -rf"))


class TestSafeEval(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(security.safe_eval("2+2"), 4)
        self.assertEqual(security.safe_eval("2*3"), 6)
        self.assertAlmostEqual(security.safe_eval("10/4"), 2.5)
        self.assertEqual(security.safe_eval("-5"), -5)
        self.assertEqual(security.safe_eval("pi"), 3.141592653589793)

    def test_rejects_dangerous(self):
        with self.assertRaises(ValueError):
            security.safe_eval("__import__('os').system('id')")
        with self.assertRaises(ValueError):
            security.safe_eval("open('/etc/passwd')")
        with self.assertRaises(ValueError):
            security.safe_eval("2**10000")
        with self.assertRaises(ValueError):
            security.safe_eval("a + " + "1" * 300)

    def test_rejects_non_string(self):
        with self.assertRaises(ValueError):
            security.safe_eval(42)


class TestCommandSafety(unittest.TestCase):
    def test_elevate_prepends_sudo_when_available(self):
        if sys.platform == "win32":
            self.skipTest("POSIX-only sudo semantics")
        with mock.patch("shutil.which", return_value="/usr/bin/sudo"):
            self.assertEqual(elevate(["pacman", "-Syu"]), ["sudo", "pacman", "-Syu"])
        with mock.patch("shutil.which", return_value=None):
            self.assertEqual(elevate(["pacman", "-Syu"]), ["pacman", "-Syu"])

    def test_powershell_arg_list(self):
        args = powershell("Get-Service")
        self.assertEqual(args, ["powershell", "-NoProfile", "-Command", "Get-Service"])
        # Argument list invocation — no shell string anywhere.
        self.assertIsInstance(args, list)


if __name__ == "__main__":
    unittest.main()
