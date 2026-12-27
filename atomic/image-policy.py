"""Install a containers/image policy for the NAS release channel."""
import json
from pathlib import Path

target = Path("/etc/containers/policy.json")
base = target if target.exists() else Path("/usr/share/containers/policy.json")
policy = json.loads(base.read_text())
policy["default"] = [{"type": "reject"}]
transports = policy.setdefault("transports", {})
transports.setdefault("docker", {})["ghcr.io/schieberegister/almalinux-zfs-nas"] = [{
    "type": "signedBy",
    "keyType": "GPGKeys",
    "keyPath": "/usr/share/almalinux-zfs-nas/project.asc",
    "signedIdentity": {"type": "matchRepository"},
}]
# The installer consumes the payload already verified with the installation media.
for transport in ("containers-storage", "oci", "oci-archive"):
    transports.setdefault(transport, {})[""] = [{"type": "insecureAcceptAnything"}]
target.write_text(json.dumps(policy, indent=2) + "\n")
