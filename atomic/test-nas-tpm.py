"""Non-privileged tests of enrollment and pool safety checks."""

from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

spec = spec_from_loader("nas_tpm", SourceFileLoader("nas_tpm", str(Path(__file__).with_name("nas-tpm"))))
nas = module_from_spec(spec)
spec.loader.exec_module(nas)


class Guards(unittest.TestCase):
    def setUp(self):
        self.data = nas.Volume.__new__(nas.Volume)
        self.data.system = False
        self.data.uuid = "0f000000-0000-4000-8000-000000000001"
        self.data.name = "luks-" + self.data.uuid
        self.data.device = "/dev/vdb"
        self.data.mapper = Path("/dev/mapper") / self.data.name
        self.data.slot = None

    def test_check_does_not_bind(self):
        with patch.object(nas.subprocess, "run") as run:
            with self.assertRaises(SystemExit):
                self.data.verify_binding(False)
            run.assert_not_called()

    def test_preexisting_keyfile_or_custom_mapping_rejected(self):
        for row in [f"other UUID={self.data.uuid} none luks",
                    f"{self.data.name} UUID={self.data.uuid} /secret luks",
                    f"{self.data.name} /dev/vdc none luks",
                    "other /dev/vdb none luks"]:
            with self.subTest(row=row), self.assertRaises(SystemExit):
                self.data.entry(row)

    def test_crypttab_is_additive_and_idempotent(self):
        existing = "# retained\nother UUID=abc none luks\n"
        extra = self.data.entry(existing)
        self.assertIn(" none luks,password-cache=no,x-initrd.attach", extra)
        with tempfile.TemporaryDirectory() as temp, patch.object(nas.subprocess, "run"):
            table = Path(temp) / "crypttab"
            with patch.object(nas, "CRYPTTAB", table):
                table.write_text(existing)
                nas.save_table(existing, extra)
                self.assertEqual(table.read_text(), existing + extra)
                self.assertEqual(self.data.entry(table.read_text()), "")
                self.assertEqual(table.stat().st_mode & 0o777, 0o600)
                with self.assertRaises(SystemExit):
                    nas.save_table(existing, extra)
                self.assertEqual(table.read_text(), existing + extra)

    def test_mixed_plaintext_root_rejected(self):
        disk = {"name": "/dev/vda3", "fstype": "crypto_LUKS", "type": "part"}
        crypt = {"type": "crypt", "children": [disk]}
        for nodes in [[disk], [crypt, disk], [{"type": "lvm", "children": [crypt, disk]}]]:
            with patch.object(nas, "output", return_value=json.dumps({"blockdevices": nodes})):
                with self.assertRaises(SystemExit):
                    nas.luks_parent("/dev/test")

    def test_unknown_tokens_or_missing_recovery_slots_rejected(self):
        for keys, pin in [(["1"], "clevis"), (["0", "1"], "systemd-tpm2")]:
            metadata = {"keyslots": keys, "tokens": {"0": {"type": pin, "keyslots": ["1"]}}}
            with patch.object(nas, "output", return_value=json.dumps(metadata)):
                with self.assertRaises(SystemExit):
                    nas.token("/dev/vda")

    def test_weak_policy_rejected(self):
        meta = {"keyslots": ["0", "1"], "tokens": {"0": {"type": "clevis", "keyslots": ["1"]}}}
        line = "1: tpm2 '" + json.dumps(dict(nas.POLICY, pcr_ids="7")) + "'"
        with patch.object(nas, "output", side_effect=[json.dumps(meta), line]):
            with self.assertRaises(SystemExit):
                nas.token("/dev/vda")

    def test_every_pool_member_is_checked(self):
        def disk(path):
            return {"vdev_type": "disk", "path": path}

        pool = {"state": "ONLINE", "vdevs": {"mirror": {"vdevs": [disk("a"), disk("b")]}},
                "spares": [disk("c")], "l2cache": [disk("d")]}
        with patch.object(nas, "output", side_effect=["tank", json.dumps({"pools": {"tank": pool}})]):
            with patch.object(nas, "luks_parent", side_effect=lambda path: path):
                self.assertEqual(list(nas.pool_devices()), list("abcd"))

    def test_existing_signature_refused(self):
        self.data.validate_mapper = Mock()
        with patch.object(nas, "output", return_value="zfs_member"), patch.object(nas.subprocess, "run") as run:
            with self.assertRaises(SystemExit):
                nas.create_pool("test", "single", [self.data])
            run.assert_not_called()

    def test_creation_uses_only_mapper_paths(self):
        self.data.validate_mapper = Mock()
        with patch.object(nas, "output", return_value=""), patch.object(nas.subprocess, "run") as run:
            with patch("builtins.input", return_value="test"), patch("builtins.print"):
                nas.create_pool("test", "single", [self.data])
            command = run.call_args.args[0]
            self.assertEqual(command[-1], str(self.data.mapper))
            self.assertNotIn(self.data.device, command)
            self.assertNotIn("-f", command)


if __name__ == "__main__":
    unittest.main()
