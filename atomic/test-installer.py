"""Exercise the actual Anaconda post-install hook with a synthetic storage request."""

import contextlib
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


config = Path(__file__).with_name("installer.toml").read_text()
hook = config.split("%post ", 1)[1].split("\n", 1)[1].split("\n%end", 1)[0]


class EnrollmentHook(unittest.TestCase):
    def setUp(self):
        self.request = SimpleNamespace(encrypted=True, passphrase="synthetic recovery value")
        self.partitioning = SimpleNamespace(PartitioningMethod="AUTO", Request=self.request)
        self.storage = SimpleNamespace(AppliedPartitioning="/test")

    def invoke(self, *, cmdline="", tpm=True, sb="SecureBoot enabled", block=True):
        def proxy(path=None):
            return self.storage if path is None else self.partitioning

        modules = {
            "pyanaconda.modules.common.constants.services": SimpleNamespace(
                STORAGE=SimpleNamespace(get_proxy=proxy)),
            "pyanaconda.modules.common.structures.partitioning": SimpleNamespace(
                PartitioningRequest=SimpleNamespace(from_structure=lambda value: value)),
            "pyanaconda.core.constants": SimpleNamespace(PARTITIONING_METHOD_AUTOMATIC="AUTO"),
        }
        log = io.StringIO()
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.dict(sys.modules, modules))
            stack.enter_context(patch.dict("os.environ"))
            stack.enter_context(patch("os.umask"))
            stack.enter_context(patch("resource.setrlimit"))
            stack.enter_context(patch.object(Path, "read_text", return_value=cmdline))
            stack.enter_context(patch.object(Path, "is_char_device", return_value=tpm))
            stack.enter_context(patch.object(Path, "is_block_device", return_value=block))
            stack.enter_context(patch("subprocess.check_output", side_effect=[
                sb, "/dev/mapper/almalinux-root[/ostree/deploy/default]"]))
            run = stack.enter_context(patch("subprocess.run"))
            stack.enter_context(contextlib.redirect_stdout(log))
            try:
                exec(hook, {})
            except SystemExit as exc:
                self.assertEqual(exc.code, 0)
                run.assert_not_called()
                self.assertIn("Manual disk unlock required", log.getvalue())
            self.assertNotIn("synthetic recovery value", log.getvalue())
            return run

    def test_only_stdin_receives_recovery_credential(self):
        self.invoke().assert_called_once_with(
            ["chroot", "/mnt/sysroot", "/usr/libexec/almalinux-zfs-nas/provision-tpm",
             "install", "/dev/mapper/almalinux-root"],
            input=self.request.passphrase.encode(), check=True)

    def test_manual_mode_or_missing_platform(self):
        for options in (dict(cmdline="quiet nas.tpm=manual"), dict(tpm=False),
                        dict(sb="SecureBoot disabled"), dict(block=False),
                        dict(sb="SecureBoot enabled\nSecureBoot validation is disabled in shim")):
            with self.subTest(options=options):
                self.invoke(**options).assert_not_called()

    def test_skip_missing_or_custom_request(self):
        self.partitioning.PartitioningMethod = "CUSTOM"
        self.invoke().assert_not_called()
        self.storage.AppliedPartitioning = ""
        self.invoke().assert_not_called()

    def test_skip_unencrypted_or_missing_passphrase(self):
        self.request.encrypted = False
        self.invoke().assert_not_called()
        self.request.encrypted = True
        self.request.passphrase = ""
        self.invoke().assert_not_called()


if __name__ == "__main__":
    unittest.main()
