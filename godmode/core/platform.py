"""Operating system and distribution detection for GODMODE."""
import os
import platform
import shutil
import sys


# Distribution ids grouped by family (detected via /etc/os-release ID / ID_LIKE).
ARCH_IDS = {
    "arch", "archarm", "manjaro", "endeavouros", "garuda", "artix",
    "parabola", "cachyos", "rebornos", "archbang",
}
DEBIAN_IDS = {
    "debian", "ubuntu", "linuxmint", "lmde", "pop", "pop_os", "elementary",
    "zorin", "devuan", "kali", "raspbian", "deepin", "antix", "mx", "neon",
    "vanilla", "tuxedo", "steamos",
}
FEDORA_IDS = {
    "fedora", "centos", "rhel", "rocky", "alma", "nobara", "amzn", "oracle",
}
SUSE_IDS = {
    "opensuse", "opensuse-leap", "opensuse-tumbleweed", "opensuse-microos",
    "sles", "sled", "sle-micro",
}

# Package managers GODMODE knows how to drive, per platform.
LINUX_PMS = ("pacman", "apt", "dnf", "yum", "zypper", "apk", "emerge")
WINDOWS_PMS = ("winget", "choco", "scoop")
MACOS_PMS = ("brew",)


class Platform:
    """Detect the current platform and available package/service managers."""

    def __init__(self):
        self.system = platform.system().lower()  # linux / darwin / windows
        self.distro_id = None
        self.distro_like = []
        self.distro_name = None
        self.version_id = None
        if self.is_linux():
            self._detect_linux_distro()

    # -- detection ---------------------------------------------------------

    def _detect_linux_distro(self):
        """Parse /etc/os-release for the distribution identity."""
        try:
            with open("/etc/os-release", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("ID=") and self.distro_id is None:
                        self.distro_id = line.split("=", 1)[1].strip().strip('"').lower()
                    elif line.startswith("ID_LIKE="):
                        like = line.split("=", 1)[1].strip().strip('"').lower()
                        self.distro_like = [x.strip() for x in like.split()]
                    elif line.startswith("PRETTY_NAME="):
                        self.distro_name = line.split("=", 1)[1].strip().strip('"')
                    elif line.startswith("VERSION_ID="):
                        self.version_id = line.split("=", 1)[1].strip().strip('"')
        except Exception:
            pass

    # -- basic predicates ---------------------------------------------------

    def is_linux(self):
        return self.system == "linux"

    def is_macos(self):
        return self.system == "darwin"

    def is_windows(self):
        return self.system == "windows"

    # -- Linux families ------------------------------------------------------

    def _in_family(self, ids, likes):
        if self.distro_id in ids:
            return True
        return any(d in likes for d in self.distro_like)

    def is_arch(self):
        if not self.is_linux():
            return False
        return self._in_family(ARCH_IDS, ("arch", "archlinux"))

    def is_debian(self):
        if not self.is_linux():
            return False
        return self._in_family(DEBIAN_IDS, ("debian", "ubuntu"))

    def is_fedora(self):
        if not self.is_linux():
            return False
        return self._in_family(FEDORA_IDS, ("fedora", "rhel"))

    def is_suse(self):
        if not self.is_linux():
            return False
        return self._in_family(SUSE_IDS, ("suse", "sles"))

    def family(self):
        """Return the Linux distribution family: arch/debian/fedora/suse."""
        if self.is_arch():
            return "arch"
        if self.is_debian():
            return "debian"
        if self.is_fedora():
            return "fedora"
        if self.is_suse():
            return "suse"
        return None

    # -- capability checks ---------------------------------------------------

    def has_command(self, cmd):
        return shutil.which(cmd) is not None

    def has_systemd(self):
        return self.has_command("systemctl")

    def has_journalctl(self):
        return self.has_command("journalctl")

    def has_launchctl(self):
        return self.has_command("launchctl")

    def has_sudo(self):
        return self.has_command("sudo")

    def is_root(self):
        """True when running with superuser privileges (POSIX only)."""
        if self.is_windows():
            return self.is_windows_admin()
        try:
            return os.geteuid() == 0
        except AttributeError:
            return False

    def is_windows_admin(self):
        """True when the Windows process is elevated (Administrator)."""
        if sys.platform != "win32":
            return False
        try:
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False

    # -- package managers ------------------------------------------------------

    def available_package_managers(self):
        """Return the list of package managers found on this system."""
        found = []
        if self.is_windows():
            candidates = WINDOWS_PMS
        elif self.is_macos():
            candidates = MACOS_PMS
        else:
            candidates = LINUX_PMS
        for pm in candidates:
            if self.has_command(pm):
                found.append(pm)
        return found

    def package_manager(self):
        """Return the preferred package manager for this platform or None."""
        available = self.available_package_managers()
        if not available:
            return None
        if self.is_windows():
            for pm in WINDOWS_PMS:
                if pm in available:
                    return pm
            return None
        if self.is_macos():
            return "brew" if "brew" in available else None
        family = self.family()
        if family == "arch":
            return "pacman" if "pacman" in available else None
        if family == "debian":
            return "apt" if "apt" in available else None
        if family == "fedora":
            if "dnf" in available:
                return "dnf"
            return "yum" if "yum" in available else None
        if family == "suse":
            return "zypper" if "zypper" in available else None
        # Unknown family: use the first generic PM available.
        for pm in ("apt", "dnf", "pacman", "zypper", "yum", "apk", "emerge"):
            if pm in available:
                return pm
        return None

    # -- display ----------------------------------------------------------------

    def pretty(self):
        """Human-readable platform description for the UI."""
        if self.is_windows():
            release = platform.release() or "?"
            return f"Windows {release}"
        if self.is_macos():
            ver, _, _ = platform.mac_ver()
            name = f"macOS {ver}" if ver else "macOS"
            pm = self.package_manager()
            return f"{name} ({pm})" if pm else name
        if self.distro_name:
            pm = self.package_manager()
            return f"{self.distro_name} ({pm})" if pm else self.distro_name
        return str(self)

    def __str__(self):
        parts = [self.system]
        if self.distro_id:
            parts.append(self.distro_id)
        return "/".join(parts)
