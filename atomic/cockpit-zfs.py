"""Adapt the 45Drives pool wizard to bootc's read-only root at image build time."""

import sys
from pathlib import Path

assets = Path(sys.argv[1])
mount_root = "/var/srv/zfs"


def replace_once(pattern, original, replacement):
    # Fail the build if a new plugin version changes the code we depend on.
    (asset,) = assets.glob(pattern)
    source = asset.read_text()
    if source.count(original) != 1:
        raise SystemExit(f"Review the atomic pool mountpoint patch for {asset.name}")
    asset.write_text(source.replace(original, replacement))


# Set the root dataset's persistent property at creation. Its children inherit
# the path and an ordinary pool import after reboot uses the same location.
replace_once(
    "index.*.js",
    'const argv = ["zpool", "create", pool.name];',
    f'''if (!isValidZfsPoolName(pool.name))
      throw new ValueError("Invalid pool name");
    const argv = ["zpool", "create", "-m", `{mount_root}/${{pool.name}}`, pool.name];''',
)

compression_row = '''createBaseVNode("p", null, [
                    _cache[1] || (_cache[1] = createTextVNode("Compression: ")),'''
replace_once(
    "ReviewTab.*.js",
    compression_row,
    f'''createBaseVNode("p", null, "Mountpoint: {mount_root}/" + unref(poolConfig).name, 1),
                  {compression_row}''',
)
