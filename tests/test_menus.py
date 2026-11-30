"""Tests for adaptive module menus across platforms."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.helpers import patched_platform, ARCH_RELEASE, UBUNTU_RELEASE, FEDORA_RELEASE, OPENSUSE_RELEASE
from godmode.core.renderer import Renderer
from godmode.modules.packages import PackagesModule
from godmode.modules.services import ServicesModule
from godmode.modules.network import NetworkModule
from godmode.modules.cleaner import CleanerModule
from godmode.modules.config import ConfigModule


def make_module(cls, system, os_release=None, commands=()):
    """Instantiate a module while the platform detection is patched."""
    with patched_platform(system, os_release, commands):
        return cls(Renderer())


def labels(module):
    return [label for _, label in module.menu_items]


class TestPackagesMenu(unittest.TestCase):
    def test_arch_menu_full(self):
        m = make_module(PackagesModule, "Linux", ARCH_RELEASE,
                        commands=("pacman", "yay", "sudo"))
        self.assertEqual(len(m.menu_items), 8)
        self.assertIn(("8", "AUR через yay"), m.menu_items)
        self.assertIn(("7", "Кэш pacman"), m.menu_items)

    def test_arch_menu_without_yay_hides_aur(self):
        # AUR requires yay: without it the item must not be shown.
        m = make_module(PackagesModule, "Linux", ARCH_RELEASE, commands=("pacman",))
        self.assertEqual(len(m.menu_items), 7)
        self.assertNotIn(("8", "AUR через yay"), m.menu_items)
        self.assertIn(("6", "Сиротские пакеты"), m.menu_items)
        self.assertIn(("7", "Кэш pacman"), m.menu_items)

    def test_debian_menu(self):
        m = make_module(PackagesModule, "Linux", UBUNTU_RELEASE, commands=("apt",))
        labels_ = labels(m)
        self.assertEqual(len(m.menu_items), 7)
        self.assertIn("Кэш apt", labels_)
        self.assertIn("Неиспользуемые пакеты (autoremove)", labels_)
        self.assertNotIn("AUR через yay", labels_)

    def test_fedora_menu(self):
        m = make_module(PackagesModule, "Linux", FEDORA_RELEASE, commands=("dnf",))
        self.assertIn("Кэш dnf", labels(m))

    def test_opensuse_menu(self):
        m = make_module(PackagesModule, "Linux", OPENSUSE_RELEASE, commands=("zypper",))
        self.assertIn("Кэш zypper", labels(m))
        self.assertIn("Пакеты-сироты (обзор)", labels(m))

    def test_windows_menu(self):
        m = make_module(PackagesModule, "Windows", None, commands=("winget",))
        self.assertEqual(len(m.menu_items), 5)  # update/search/install/remove/list only
        self.assertNotIn("Кэш pacman", labels(m))

    def test_macos_menu(self):
        m = make_module(PackagesModule, "Darwin", None, commands=("brew",))
        labels_ = labels(m)
        self.assertEqual(len(m.menu_items), 7)
        self.assertIn("Кэш brew (cleanup)", labels(m))

    def test_no_pm_menu(self):
        m = make_module(PackagesModule, "Linux", ARCH_RELEASE, commands=())
        # Base actions stay visible; _check_supported explains the problem.
        self.assertEqual(len(m.menu_items), 5)


class TestServicesMenu(unittest.TestCase):
    def test_systemd_menu(self):
        m = make_module(ServicesModule, "Linux", ARCH_RELEASE,
                         commands=("systemctl", "journalctl"))
        self.assertEqual(len(m.menu_items), 8)
        self.assertIn(("8", "Логи сервиса"), m.menu_items)

    def test_windows_menu(self):
        m = make_module(ServicesModule, "Windows", None, commands=("powershell",))
        self.assertEqual(len(m.menu_items), 8)
        self.assertIn(("7", "Тип запуска службы"), m.menu_items)

    def test_macos_menu_with_brew(self):
        m = make_module(ServicesModule, "Darwin", None, commands=("launchctl", "brew"))
        self.assertEqual(len(m.menu_items), 5)

    def test_macos_menu_without_brew(self):
        m = make_module(ServicesModule, "Darwin", None, commands=("launchctl",))
        self.assertEqual(len(m.menu_items), 3)

    def test_no_backend(self):
        m = make_module(ServicesModule, "Darwin", None, commands=())
        self.assertEqual(m.menu_items, [])


class TestNetworkMenu(unittest.TestCase):
    def test_linux_menu_with_nmcli(self):
        m = make_module(NetworkModule, "Linux", ARCH_RELEASE,
                        commands=("nmcli", "iw", "speedtest-cli"))
        self.assertIn(("7", "NetworkManager"), m.menu_items)
        self.assertIn(("6", "Скорость сети"), m.menu_items)

    def test_linux_menu_without_nmcli(self):
        m = make_module(NetworkModule, "Linux", ARCH_RELEASE, commands=())
        self.assertNotIn(("7", "NetworkManager"), m.menu_items)
        self.assertNotIn(("6", "Скорость сети"), m.menu_items)

    def test_windows_menu(self):
        m = make_module(NetworkModule, "Windows", None, commands=("powershell",))
        self.assertIn(("7", "Сетевые адаптеры"), m.menu_items)

    def test_macos_menu(self):
        m = make_module(NetworkModule, "Darwin", None, commands=())
        self.assertIn(("7", "Сетевые сервисы"), m.menu_items)


class TestCleanerMenu(unittest.TestCase):
    def test_arch_menu(self):
        m = make_module(CleanerModule, "Linux", ARCH_RELEASE, commands=("pacman",))
        labels_ = labels(m)
        self.assertIn("Кэш pacman", labels_)
        self.assertIn("Сиротские пакеты", labels_)

    def test_debian_menu(self):
        m = make_module(CleanerModule, "Linux", UBUNTU_RELEASE, commands=("apt",))
        labels_ = labels(m)
        self.assertIn("Кэш apt", labels_)
        self.assertIn("Неиспользуемые пакеты (autoremove)", labels_)

    def test_windows_menu(self):
        m = make_module(CleanerModule, "Windows", None, commands=("winget",))
        labels_ = labels(m)
        self.assertNotIn("Кэш пользователя", labels_)  # no ~/.cache on Windows
        self.assertIn("Временные файлы", labels_)
        self.assertIn("Использование диска", labels_)

    def test_macos_menu(self):
        m = make_module(CleanerModule, "Darwin", None, commands=("brew",))
        self.assertIn("Кэш brew (cleanup)", labels(m))


class TestConfigMenu(unittest.TestCase):
    def test_linux_menu(self):
        m = make_module(ConfigModule, "Linux", ARCH_RELEASE, commands=())
        labels_ = labels(m)
        self.assertIn("Hyprland", labels_)
        self.assertIn("Waybar", labels_)
        self.assertIn("Открыть произвольный файл", labels_)
        self.assertIn("Резервная копия файла", labels_)

    def test_windows_menu(self):
        m = make_module(ConfigModule, "Windows", None, commands=("powershell",))
        labels_ = labels(m)
        self.assertIn("PowerShell профиль", labels_)
        self.assertIn("Windows Terminal", labels_)
        self.assertIn("Git (~/.gitconfig)", labels_)
        self.assertIn("WSL (~/.wslconfig)", labels_)

    def test_macos_menu(self):
        m = make_module(ConfigModule, "Darwin", None, commands=())
        labels_ = labels(m)
        self.assertIn("zsh (~/.zshrc)", labels_)
        self.assertIn("Git (~/.gitconfig)", labels_)
        self.assertNotIn("Hyprland", labels_)


if __name__ == "__main__":
    unittest.main()
