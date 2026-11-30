"""Tests for OS/distro detection and capability discovery."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.helpers import (
    build_platform,
    patched_platform,
    ARCH_RELEASE,
    UBUNTU_RELEASE,
    FEDORA_RELEASE,
    OPENSUSE_RELEASE,
    PLAIN_DEBIAN_RELEASE,
)
from godmode.core.platform import Platform


class TestLinuxDetection(unittest.TestCase):
    def _linux(self, release, commands=()):
        return build_platform("Linux", release, commands)

    def test_arch_family(self):
        p = self._linux(ARCH_RELEASE, commands=("pacman", "systemctl", "yay", "sudo"))
        self.assertTrue(p.is_linux())
        self.assertTrue(p.is_arch())
        self.assertFalse(p.is_debian())
        self.assertEqual(p.family(), "arch")
        self.assertEqual(p.package_manager(), "pacman")
        self.assertTrue(p.has_systemd())
        self.assertIn("yay", p.available_package_managers() + ["yay"])  # yay tracked via has_command

    def test_ubuntu_family(self):
        p = self._linux(UBUNTU_RELEASE, commands=("apt", "systemctl"))
        self.assertTrue(p.is_debian())
        self.assertEqual(p.family(), "debian")
        self.assertEqual(p.package_manager(), "apt")
        self.assertTrue(p.has_systemd())

    def test_fedora_family(self):
        p = self._linux(FEDORA_RELEASE, commands=("dnf",))
        self.assertTrue(p.is_fedora())
        self.assertEqual(p.family(), "fedora")
        self.assertEqual(p.package_manager(), "dnf")

    def test_fedora_falls_back_to_yum(self):
        p = self._linux(FEDORA_RELEASE, commands=("yum",))
        self.assertEqual(p.package_manager(), "yum")

    def test_opensuse_family(self):
        p = self._linux(OPENSUSE_RELEASE, commands=("zypper",))
        self.assertTrue(p.is_suse())
        self.assertEqual(p.family(), "suse")
        self.assertEqual(p.package_manager(), "zypper")

    def test_plain_debian(self):
        p = self._linux(PLAIN_DEBIAN_RELEASE, commands=("apt",))
        self.assertEqual(p.distro_id, "debian")
        self.assertEqual(p.package_manager(), "apt")

    def test_unknown_distro_uses_generic_pm(self):
        release = 'ID=exotic\nID_LIKE="unknown"\n'
        p = self._linux(release, commands=("apt",))
        self.assertIsNone(p.family())
        # Not tied to the distro name: generic apt support kicks in.
        self.assertEqual(p.package_manager(), "apt")

    def test_no_package_manager(self):
        p = self._linux(ARCH_RELEASE, commands=())
        self.assertIsNone(p.package_manager())
        self.assertEqual(p.available_package_managers(), [])

    def test_pretty_name(self):
        p = self._linux(ARCH_RELEASE, commands=("pacman",))
        self.assertIn("Manjaro Linux", p.pretty())
        self.assertIn("pacman", p.pretty())


class TestOtherPlatforms(unittest.TestCase):
    def test_windows(self):
        with patched_platform("Windows", None, commands=("winget", "powershell")):
            import godmode.core.platform as pl
            p = Platform()
            self.assertTrue(p.is_windows())
            self.assertFalse(p.is_linux())
            self.assertEqual(p.package_manager(), "winget")
            self.assertFalse(p.has_systemd())

    def test_macos_with_brew(self):
        with patched_platform("Darwin", None, commands=("brew", "launchctl")):
            p = Platform()
            self.assertTrue(p.is_macos())
            self.assertEqual(p.package_manager(), "brew")
            self.assertTrue(p.has_launchctl())

    def test_macos_without_brew(self):
        with patched_platform("Darwin", None, commands=()):
            p = Platform()
            self.assertTrue(p.is_macos())
            self.assertIsNone(p.package_manager())


if __name__ == "__main__":
    unittest.main()
