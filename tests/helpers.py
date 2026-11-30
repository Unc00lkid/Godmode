"""Shared test helpers: build fake platforms with patched detection."""
import io
import os
import sys
from contextlib import ExitStack
import unittest.mock as mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from godmode.core.platform import Platform  # noqa: E402

ARCH_RELEASE = """NAME="Manjaro Linux"
ID=manjaro
ID_LIKE=arch
PRETTY_NAME="Manjaro Linux"
"""

UBUNTU_RELEASE = """PRETTY_NAME="Ubuntu 22.04 LTS"
NAME="Ubuntu"
VERSION_ID="22.04"
ID=ubuntu
ID_LIKE=debian
"""

FEDORA_RELEASE = """NAME="Fedora Linux"
ID=fedora
ID_LIKE=rhel
"""

OPENSUSE_RELEASE = """NAME="openSUSE Tumbleweed"
ID=opensuse-tumbleweed
ID_LIKE=suse
"""

PLAIN_DEBIAN_RELEASE = """PRETTY_NAME="Debian GNU/Linux 12"
ID=debian
"""


def _fake_open(content):
    """Return an open() replacement that serves `content` for /etc/os-release."""

    def patched(file, *args, **kwargs):
        if isinstance(file, str) and file.endswith("os-release"):
            return io.StringIO(content)
        return io.open(file, *args, **kwargs)

    return patched


def patched_platform(system, os_release=None, commands=()):
    """Context manager under which Platform() sees the fake environment."""
    stack = ExitStack()
    stack.enter_context(
        mock.patch("godmode.core.platform.platform.system", return_value=system)
    )
    if os_release is not None:
        stack.enter_context(mock.patch("builtins.open", side_effect=_fake_open(os_release)))
    stack.enter_context(
        mock.patch(
            "shutil.which",
            side_effect=lambda cmd: f"/usr/bin/{cmd}" if cmd in commands else None,
        )
    )
    return stack


def build_platform(system, os_release=None, commands=()):
    """Build a Platform under the fake environment and freeze its
    capability checks, so later calls don't hit the real OS."""
    with patched_platform(system, os_release, commands):
        p = Platform()
        frozen = set(commands)
        p.has_command = lambda cmd: cmd in frozen
    return p
