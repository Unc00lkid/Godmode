"""Operating system and distribution detection for GODMODE."""
import os
import platform
import shutil


class Platform:
    """Detect the current platform and available package/service managers."""

    def __init__(self):
        self.system = platform.system().lower()
        self.distro_id = None
        self.distro_like = []
        self._detect_linux_distro()

    def _detect_linux_distro(self):
        if self.system != "linux":
            return
        try:
            with open("/etc/os-release", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("ID="):
                        self.distro_id = line.split("=", 1)[1].strip().strip('"').lower()
                    elif line.startswith("ID_LIKE="):
                        like = line.split("=", 1)[1].strip().strip('"').lower()
                        self.distro_like = [x.strip() for x in like.split()]
        except Exception:
            pass

    def is_linux(self):
        return self.system == "linux"

    def is_macos(self):
        return self.system == "darwin"

    def is_arch(self):
        if not self.is_linux():
            return False
        if self.distro_id in ("arch", "manjaro", "endeavouros", "garuda", "artix"):
            return True
        return any(d in ("arch", "archlinux") for d in self.distro_like)

    def is_debian(self):
        if not self.is_linux():
            return False
        if self.distro_id in ("debian", "ubuntu", "linuxmint", "pop", "elementary", "zorin"):
            return True
        return any(d in ("debian", "ubuntu") for d in self.distro_like)

    def is_fedora(self):
        if not self.is_linux():
            return False
        if self.distro_id in ("fedora", "centos", "rhel", "rocky", "alma", "nobara"):
            return True
        return any(d in ("fedora", "rhel") for d in self.distro_like)

    def package_manager(self):
        if self.is_arch():
            return "pacman"
        if self.is_debian():
            return "apt"
        if self.is_fedora():
            return "dnf"
        return None

    def has_systemd(self):
        return shutil.which("systemctl") is not None

    def has_command(self, cmd):
        return shutil.which(cmd) is not None

    def __str__(self):
        parts = [self.system]
        if self.distro_id:
            parts.append(self.distro_id)
        return "/".join(parts)
