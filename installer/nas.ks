# Local AlmaLinux NAS installer. Storage and credentials are selected on the target.
lang en_US.UTF-8
keyboard --xlayouts=us
timezone Europe/Berlin --utc
url --url=file:///run/nas-media

%pre --interpreter=/usr/bin/python3 --erroronfail --log=/tmp/nas-source.log
import os
from pathlib import Path
import re
import subprocess

target = Path("/run/nas-media")
target.mkdir(exist_ok=True)
def matches(path):
    try:
        return (path / ".nas-install-media").read_text().strip() == "AlmaLinux-10.3-NAS-r5-rc1" and (path / "repodata/repomd.xml").is_file()
    except OSError:
        return False

def mountpoints():
    yield Path("/run/install/repo")
    yield Path("/run/install/source")
    yield Path("/run/initramfs/live")
    for record in Path("/proc/self/mountinfo").read_text().splitlines():
        left, right = record.split(" - ", 1)
        if right.split()[0] in ("iso9660", "udf"):
            yield Path(re.sub(r"\\([0-7]{3})", lambda value: chr(int(value.group(1), 8)), left.split()[4]))

if not matches(target):
    for source in mountpoints():
        if source != target and matches(source):
            subprocess.run(["mount", "--bind", str(source), str(target)], check=True)
            print("Using local installer at", source)
            break
    else:
        devices = ["/dev/mapper/ventoy", "/dev/disk/by-label/ALMA10_3_NAS"]
        scan = subprocess.run(["blkid", "-t", "TYPE=iso9660", "-o", "device"], capture_output=True, text=True)
        for device in dict.fromkeys(devices + scan.stdout.splitlines()):
            if not os.path.exists(device):
                continue
            result = subprocess.run(["mount", "-t", "iso9660", "-o", "ro,nosuid,nodev", device, str(target)])
            if result.returncode:
                continue
            if matches(target):
                print("Using local installer device", device)
                break
            subprocess.run(["umount", str(target)], check=True)
if not matches(target):
    raise SystemExit("The AlmaLinux NAS r5 RC1 installation medium could not be read. Keep its USB or ISO connected.")

# USB installers presented by Ventoy use a device-mapper target on a USB partition.
# Exclude only the disks proven to back our read-only installation filesystem.
def parent_disks(path, visited):
    if path in visited or not os.path.exists(path):
        return set()
    visited.add(path)
    rows = subprocess.run(["lsblk", "--inverse", "--noheadings", "--raw", "--paths",
                           "--output", "NAME,TYPE", path], capture_output=True, text=True, check=True)
    disks = set()
    for row in rows.stdout.splitlines():
        device, kind = row.rsplit(None, 1)
        if kind == "disk":
            disks.add(Path(device).name)
        elif kind == "loop":
            backing = subprocess.run(["losetup", "-n", "-O", "BACK-FILE", device],
                                     capture_output=True, text=True, check=True).stdout.strip()
            if os.path.isfile(backing):
                disks.update(parent_disks(mount_source(backing), visited))
    return disks

def mount_source(path):
    name = subprocess.run(["findmnt", "-nro", "SOURCE", "-T", str(path)],
                          capture_output=True, text=True, check=True).stdout.strip()
    return name.split("[", 1)[0]

excluded = sorted(parent_disks(mount_source(target), set()))
if any(not re.fullmatch(r"[a-zA-Z0-9._-]+", disk) for disk in excluded):
    raise SystemExit("Cannot safely identify the installer disk.")
Path("/tmp/nas-installer-disk.ks").write_text(
    ("ignoredisk --drives=" + ",".join(excluded) + "\n") if excluded else "# Optical installation media\n")
print("Installer backing disks excluded from storage selection:", excluded)
%end

%include /tmp/nas-installer-disk.ks

selinux --enforcing
firewall --enabled --service=ssh,cockpit,samba,nfs
services --enabled="cockpit.socket,sshd,smb,nfs-server"

%packages
@^minimal-environment
glibc-langpack-en
langpacks-en
kernel
kernel-modules
zfs
kmod-zfs
zfs-release
epel-release
cockpit
cockpit-zfs
cockpit-file-sharing
cockpit-alerts
python3-libzfs
samba
samba-client
nfs-utils
firewalld
dnf-plugins-core
policycoreutils-python-utils
openssh-server
%end

%post --erroronfail --log=/root/nas-install.log
set -eu
dnf config-manager --set-disabled zfs
dnf config-manager --set-enabled crb zfs-2.4-kmod
# The 45Drives File Sharing module uses Samba's registry for share definitions.
sed -i '/^\[global\]/a\        include = registry' /etc/samba/smb.conf
testparm -s >/dev/null
mkdir -p /etc/exports.d
touch /etc/exports.d/cockpit-file-sharing.exports
%end

%post --nochroot --interpreter=/usr/bin/python3 --erroronfail --log=/mnt/sysroot/root/nas-secure-boot-install.log
from pathlib import Path
from shutil import copyfile
import subprocess

source = Path("/run/nas-media/NAS-Secure-Boot")
destination = Path("/mnt/sysroot/root/NAS-Secure-Boot")
destination.mkdir(mode=0o700, exist_ok=True)
for name in ("README.md", "sign-nas-zfs", "kernel-devel-6.12.0-264.24.1.el10_3.x86_64.rpm", "kmod-zfs-2.4.5-1.el10.x86_64.rpm"):
    target = destination / name
    copyfile(source / name, target)
    target.chmod(0o755 if name == "sign-nas-zfs" else 0o644)
    print("Copied", name)
extra = Path("/run/nas-media/NAS-Setup")
for name, path, mode in (
    ("nas-zfs-can-load", "/usr/local/libexec/nas-zfs-can-load", 0o755),
    ("nas-zfs-load.service", "/etc/systemd/system/nas-zfs-load.service", 0o644),
    ("nas-first-login", "/usr/local/sbin/nas-first-login", 0o755),
    ("nas-first-login.sh", "/etc/profile.d/nas-first-login.sh", 0o644),
):
    target = Path("/mnt/sysroot" + path)
    target.parent.mkdir(parents=True, exist_ok=True)
    copyfile(extra / name, target)
    target.chmod(mode)
subprocess.run(["systemctl", "--root=/mnt/sysroot", "enable", "nas-zfs-load.service"], check=True)
state = Path("/mnt/sysroot/var/lib/nas-first-boot")
state.mkdir(mode=0o755, exist_ok=True)
(state / "pending").touch(mode=0o644)
%end
