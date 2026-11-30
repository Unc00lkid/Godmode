"""Security tests for the CLEANER module: target guards, symlink-safe
deletion and the never-leave-the-target rule."""
import os
import sys
import tempfile
import unittest
import unittest.mock as mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.helpers import patched_platform, ARCH_RELEASE
from godmode.core.renderer import Renderer
from godmode.modules.cleaner import (
    CleanerModule,
    is_safe_target,
    is_safe_temp_target,
    is_safe_cache_target,
)

HOME = os.path.realpath(os.path.expanduser("~"))


def make_cleaner(system="Linux", release=ARCH_RELEASE, commands=("pacman",)):
    with patched_platform(system, release, commands):
        m = CleanerModule(Renderer())
    # Initialize the cell grid (normally done by draw() in the run loop).
    m.renderer.clear()
    m.renderer.flush = lambda: None
    m.wait = lambda: None
    return m


class TestTargetGuards(unittest.TestCase):
    def test_root_rejected(self):
        self.assertFalse(is_safe_target("/"))
        self.assertFalse(is_safe_temp_target("/"))

    def test_home_rejected(self):
        self.assertFalse(is_safe_target(HOME))
        self.assertFalse(is_safe_temp_target(HOME))
        self.assertFalse(is_safe_cache_target(HOME))

    def test_critical_directories_rejected(self):
        for path in ("/usr", "/etc", "/var", "/bin", "/sbin", "/boot",
                     "/dev", "/proc", "/sys", "/run", "/home"):
            self.assertFalse(is_safe_target(path), path)

    def test_temp_whitelist(self):
        self.assertTrue(is_safe_temp_target("/tmp"))
        self.assertTrue(is_safe_temp_target("/var/tmp"))
        # macOS-style per-user temp directory.
        self.assertTrue(is_safe_temp_target("/var/folders/zy/T"))
        # A directory that merely happens to be $TMPDIR but is not a
        # recognized temp directory name is rejected.
        self.assertFalse(is_safe_temp_target(os.path.join(HOME, "stuff")))

    def test_cache_requires_dotcache_directly_in_home(self):
        self.assertTrue(is_safe_cache_target(os.path.join(HOME, ".cache")))
        self.assertFalse(is_safe_cache_target(os.path.join(HOME, ".config")))
        self.assertFalse(is_safe_cache_target(os.path.join(HOME, "sub", ".cache")))
        # A ~/.cache symlinked elsewhere is refused (realpath check).
        self.assertFalse(is_safe_cache_target(os.path.join(HOME, "..", "escape")))


@unittest.skipIf(os.name == "nt", "POSIX filesystem integration test")
class TestSafeClear(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp(prefix="godmode-test-")
        self.target = os.path.join(self.base, "tmp")
        os.makedirs(self.target)
        # Data that must survive: outside the target, pointed to by a symlink.
        self.outside = os.path.join(self.base, "outside.txt")
        with open(self.outside, "w") as f:
            f.write("precious")
        # Regular file inside the target.
        with open(os.path.join(self.target, "junk.txt"), "w") as f:
            f.write("junk")
        # Subdirectory inside the target.
        os.makedirs(os.path.join(self.target, "dir"))
        with open(os.path.join(self.target, "dir", "junk2.txt"), "w") as f:
            f.write("junk")
        # Symlink to a file outside the target.
        os.symlink(self.outside, os.path.join(self.target, "link.txt"))
        # Symlink to a directory outside the target.
        outside_dir = os.path.join(self.base, "outside_dir")
        os.makedirs(outside_dir)
        with open(os.path.join(outside_dir, "keep.txt"), "w") as f:
            f.write("keep")
        os.symlink(outside_dir, os.path.join(self.target, "link_dir"))

    def tearDown(self):
        import shutil

        shutil.rmtree(self.base, ignore_errors=True)

    def test_symlinks_removed_not_followed(self):
        m = make_cleaner()
        removed, skipped = m._clear_dir_contents(self.target)
        self.assertGreater(removed, 0)
        self.assertEqual(os.listdir(self.target), [])
        # The symlink targets were NOT touched.
        self.assertTrue(os.path.exists(self.outside))
        self.assertTrue(os.path.exists(os.path.join(self.base, "outside_dir", "keep.txt")))

    def test_nothing_outside_target_deleted(self):
        m = make_cleaner()
        m._clear_dir_contents(self.target)
        # Everything outside the target survived.
        for name in ("outside.txt", "outside_dir"):
            self.assertTrue(os.path.exists(os.path.join(self.base, name)))

    def test_missing_target_is_noop(self):
        m = make_cleaner()
        removed, skipped = m._clear_dir_contents(os.path.join(self.base, "nope"))
        self.assertEqual((removed, skipped), (0, 0))


@unittest.skipIf(os.name == "nt", "POSIX HOME-based integration test")
class TestGuardedFlows(unittest.TestCase):
    def test_temp_files_abort_on_unsafe_tmpdir(self):
        # A hostile/incorrect TMPDIR pointing at the home directory must
        # abort BEFORE any confirmation or deletion.
        m = make_cleaner()
        with mock.patch("tempfile.gettempdir", return_value=HOME), \
             mock.patch("godmode.modules.cleaner.confirm",
                        side_effect=AssertionError("confirm must not be called")):
            m.temp_files()  # must abort without asking
        self.assertTrue(os.path.isdir(HOME))  # trivially: nothing happened

    def test_user_cache_deletes_only_dotcache(self):
        # Sandboxed HOME: the real user home is untouched.
        base = tempfile.mkdtemp(prefix="godmode-home-")
        home = os.path.join(base, "homedir")
        cache = os.path.join(home, ".cache")
        os.makedirs(cache)
        with open(os.path.join(cache, "app.bin"), "w") as f:
            f.write("x")
        # Precious file in the sandbox home, outside .cache.
        with open(os.path.join(home, "precious.txt"), "w") as f:
            f.write("keep me")
        m = make_cleaner()
        with mock.patch.dict(os.environ, {"HOME": home}), \
             mock.patch("godmode.modules.cleaner.confirm", return_value=True):
            m.user_cache()
        self.assertEqual(os.listdir(cache), [])
        self.assertTrue(os.path.exists(os.path.join(home, "precious.txt")))
        import shutil

        shutil.rmtree(base, ignore_errors=True)

    def test_user_cache_aborts_when_dotcache_escapes_home(self):
        # A ~/.cache symlinked outside the home directory must be refused.
        base = tempfile.mkdtemp(prefix="godmode-home-")
        home = os.path.join(base, "homedir")
        os.makedirs(home)
        escape = os.path.join(base, "escape")
        os.makedirs(escape)
        with open(os.path.join(escape, "data.txt"), "w") as f:
            f.write("keep")
        os.symlink(escape, os.path.join(home, ".cache"))
        m = make_cleaner()
        with mock.patch.dict(os.environ, {"HOME": home}), \
             mock.patch("godmode.modules.cleaner.confirm",
                        side_effect=AssertionError("confirm must not be called")):
            m.user_cache()  # realpath escapes home -> abort before confirm
        self.assertEqual(os.listdir(escape), ["data.txt"])
        import shutil

        shutil.rmtree(base, ignore_errors=True)


class TestPackagesDefensive(unittest.TestCase):
    def test_autoremove_not_supported_message(self):
        # winget has no autoremove: entering 6 must inform the user
        # instead of silently doing nothing.
        from godmode.modules.packages import PackagesModule
        from tests.helpers import patched_platform
        with patched_platform("Windows", None, ("winget",)):
            m = PackagesModule(Renderer())
        m.renderer.clear()
        m.renderer.flush = lambda: None
        m.wait = lambda: None
        with mock.patch("godmode.modules.packages.confirm",
                        side_effect=AssertionError("confirm must not be called")):
            m._pkg_autoremove()
        screen = "\n".join(
            "".join(ch for ch, _ in row) for row in m.renderer.grid
        )
        self.assertIn("не поддерживается", screen)


if __name__ == "__main__":
    unittest.main()
