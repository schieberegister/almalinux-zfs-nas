"""Simulate interruption and unexpected storage changes without a live TPM."""
import json
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch, Mock

src = Path(__file__).parent
spec = spec_from_loader("provision", SourceFileLoader("provision", str(src / "provision-tpm")))
tpm = module_from_spec(spec)
with patch("runpy.run_path", return_value=runpy.run_path(str(src / "nas-tpm"))):
    spec.loader.exec_module(tpm)


class Provision(unittest.TestCase):
    def setUp(self):
        old = {"slot": "1", "pcrs": tpm.INSTALL, "token": "original"}
        self.new = {"slot": "2", "pcrs": tpm.FINAL, "token": "replacement"}
        self.state = {"uuid": "test", "active": old}
        self.slots = {"1": old}
        self.commands = []
        self.checked = []
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for obj, name, value in [
            (tpm, "STATE", Path(tmp.name) / "record"),
            (tpm, "bindings", lambda dev: self.slots.copy()),
            (tpm.nas, "verify", lambda dev, slot: self.checked.append(slot)),
            (tpm.nas, "token", lambda dev: next(iter(self.slots))),
            (tpm.subprocess, "run", self.run_command),
            (tpm.subprocess, "Popen", Mock()),
        ]:
            p = patch.object(obj, name, value)
            p.start()
            self.addCleanup(p.stop)
        tpm.save(self.state)

    def run_command(self, cmd, **kwargs):
        self.commands.append(cmd)
        if "unbind" in cmd:
            slot = cmd[cmd.index("-s") + 1]
            self.assertEqual(slot, "1")
            self.assertEqual(self.checked, ["2"])
            self.assertEqual(json.loads(tpm.STATE.read_text())["pending"], self.new)
            del self.slots[slot]
        else:
            self.fail(f"Unexpected command {cmd}")

    def test_change_only_after_verified_binding(self):
        self.slots["2"] = self.new
        tpm.rotate("/dev/fake", self.state, tpm.FINAL)
        self.assertEqual(self.slots, {"2": self.new})
        self.assertFalse(tpm.STATE.exists())

    def test_verification_failure_preserves_original(self):
        self.slots["2"] = self.new
        with patch.object(tpm.nas, "verify", side_effect=SystemExit("failed")):
            with self.assertRaises(SystemExit):
                tpm.rotate("/dev/fake", self.state, tpm.FINAL)
        self.assertEqual(self.commands, [])
        self.assertIn("1", self.slots)

    def test_tampered_old_token(self):
        self.slots["1"] = dict(self.slots["1"], token="different")
        with self.assertRaises(SystemExit):
            tpm.rotate("/dev/fake", self.state, tpm.FINAL)
        self.assertEqual(self.commands, [])

    def test_resume_after_old_slot_removal(self):
        self.state["pending"] = self.new
        self.slots = {"2": self.new}
        tpm.rotate("/dev/fake", self.state, tpm.FINAL)
        self.assertEqual(self.checked, ["2"])
        self.assertFalse(tpm.STATE.exists())
        self.assertEqual(self.commands, [])

    def test_no_downgrade(self):
        self.state["active"]["pcrs"] = tpm.FINAL
        with self.assertRaises(SystemExit):
            tpm.rotate("/dev/fake", self.state, tpm.INSTALL)
        self.assertEqual(self.commands, [])

    def test_never_repurpose_slot_zero(self):
        bad = {"tokens": {"0": {"type": "clevis", "keyslots": ["0"]}}, "keyslots": {"0": {}}}
        with patch.object(tpm, "bindings", original_bindings), patch.object(tpm, "metadata", return_value=bad):
            with self.assertRaises(SystemExit):
                tpm.bindings("/dev/fake")

    def test_no_marker_no_work(self):
        tpm.STATE.unlink()
        tpm.finish()
        self.assertEqual(self.commands, [])


original_bindings = tpm.bindings

if __name__ == "__main__":
    unittest.main()
