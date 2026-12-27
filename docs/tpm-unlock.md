# Automatic TPM2 unlock for the system and ZFS

**RC3 includes the TPM2 helper.** Follow the prerequisites below and go straight to [enroll and verify](#enroll-and-verify). On RC2, use the [standalone helper](#install-the-signed-helper-on-rc2) or upgrade the system first.

The standard encrypted installation puts the OS, persistent state and swap in one LUKS2 container. Each ZFS member gets a separate LUKS2 container. That protects pool labels, dataset names, metadata and file contents on the data drives. The TPM unlocks the disks before ZFS imports its pools. The administrator still needs to log in.

**What stays readable** — The EFI system partition, `/boot`, partition tables and LUKS headers are readable. The LUKS header holds a TPM-protected Clevis token. No plaintext key file is installed. Secrets necessarily exist in memory while the NAS is running. Automatic unlock also means someone with the complete NAS can boot it in its trusted configuration. Use strong administrator credentials, restrict remote access and protect the chassis.

## Before enrollment

If `mokutil --sb-state` reports `SecureBoot disabled`, the helper will stop before touching disk keys. With a local or remote firmware console and your recovery credentials available, enable Secure Boot in the motherboard settings. Reboot and check that `mokutil --sb-state` reports `SecureBoot enabled` with no warning about shim validation. Then complete certificate enrollment. Neither a reinstall nor clearing the TPM is required to enable Secure Boot on a compatible UEFI installation.

1. Enable the AMD firmware TPM (fTPM) or another TPM 2.0 device and UEFI Secure Boot. Finish [enrolling the project module certificate](../atomic/README.md#shared-secure-boot-certificate). Never clear a TPM to enable this feature.
2. Install with **Encrypt my data** selected. For an existing installation, inspect the devices below. The system volume and disk swap must be inside the encrypted mapping. The tool refuses plaintext devices. It cannot convert an unencrypted system or pool in place.
3. Save each recovery passphrase offline in a protected vault, record the drive serial and LUKS UUID, and verify your backups. Use a protected console for passphrase entry. Have console access for the first reboot and any boot changes.

```bash
mokutil --sb-state
sudo mokutil --test-key /usr/share/almalinux-zfs-nas/nas-module.der
ls -l /dev/tpmrm0
lsblk -o NAME,TYPE,FSTYPE,SERIAL,SIZE,MOUNTPOINTS
sudo zpool status -P
```

**Existing pools** — The helper looks at all imported online pools, including auxiliary devices. A raw ZFS disk, even one containing natively encrypted datasets, needs migration to encrypted storage for this layout. Copy to a separately prepared LUKS2-backed pool, verify the restored data and retain the original disks until recovery is proven. Never run `luksFormat` on a disk with data you need. Native ZFS encryption has a separate unlock step for each encryption root. This helper leaves those keys alone. Offline pools and disconnected disks must be checked separately.

## Install the signed helper on RC2

Skip this section on RC3. On RC2, either upgrade the atomic deployment or install the standalone helper from this pinned revision. These commands check the signature against the public key in the installed image. For this standalone installation only, substitute `sudo /etc/nas-tpm` for `sudo nas-tpm` in the examples below.

```bash
(
  set -eu
  work=$(mktemp -d)
  cd "$work"
  base=https://raw.githubusercontent.com/schieberegister/almalinux-zfs-nas/12a0ccfcd3d40bf5e6c28069a31b0edf8ab220bb/atomic
  curl -fsSLO "$base/nas-tpm"
  curl -fsSLO "$base/nas-tpm.asc"
  gpg --batch --dearmor -o project.gpg /usr/share/almalinux-zfs-nas/project.asc
  gpgv --keyring "$work/project.gpg" nas-tpm.asc nas-tpm
  sudo install -m 0755 nas-tpm /etc/nas-tpm
  sudo restorecon /etc/nas-tpm
)
```

## Enroll and verify

The installed RC3 tool is `/usr/sbin/nas-tpm`. For a system with existing imported pools on standard `/dev/mapper/luks-<UUID>` mappings, run the commands below. The same commands cover a system before any data disks are installed.

```bash
sudo nas-tpm enroll
sudo nas-tpm check
```

Enter the existing recovery passphrase once per new LUKS2 volume at the hidden prompt. Clevis adds an independent TPM-protected keyslot and keeps the existing passphrase. The tool checks the TPM key against that slot through an anonymous pipe. It adds required UUID-based data mappings to `/etc/crypttab`. The console may briefly display a password request while Clevis answers it. Wait for the command to finish.

An existing matching binding is verified on repeat runs. A conflicting mapping, a different token or a failed unseal stops the operation. If enrollment stops partway through, earlier successful bindings remain. Fix the issue and repeat enrollment. Do not reboot until the verification succeeds and recovery credentials are available.

## New ZFS data disks

Use the helper to create the pool. The ordinary Cockpit pool wizard can still create plaintext pools. Keep every member, spare, log and cache on encrypted mappings, including future replacements.

**Destructive preparation for blank disks only.** Check serial numbers with `lsblk` and replace the example paths. Each `luksFormat` operation overwrites disk metadata. Skip this step for an existing LUKS2 volume. Set an independent strong recovery passphrase per disk.

```bash
a=/dev/disk/by-id/REPLACE_WITH_FIRST_BLANK_DRIVE
b=/dev/disk/by-id/REPLACE_WITH_SECOND_BLANK_DRIVE
sudo cryptsetup luksFormat --type luks2 "$a"
sudo cryptsetup luksFormat --type luks2 "$b"
```

Enroll the disks and create a two-drive mirror named `tank`. Supply the outer LUKS device paths to the helper. It opens them, checks their identity and passes only the decrypted mapper paths to ZFS. It refuses recognized existing filesystem signatures. Confirm the pool name after checking the displayed devices.

```bash
sudo nas-tpm enroll "$a" "$b"
sudo nas-tpm create --layout mirror tank "$a" "$b"
sudo nas-tpm check
sudo zpool status -P tank
```

The mountpoint is `/var/srv/zfs/tank`. Create child datasets and shares in Cockpit. For one disposable test drive the command is `sudo nas-tpm create tank "$a"`. A single disk has no redundancy. The helper also accepts `--layout raidz1` or `--layout raidz2` for one RAIDZ group.

## Boot and recovery

Reboot with console access. Wait for automatic unlock, then verify every expected pool, dataset and share. Check a known file. A successful helper check covers the system and currently imported pools plus any devices explicitly passed to it. An absent pool will need investigation even if the command passes.

```bash
sudo nas-tpm check
sudo zpool status -P
sudo zfs list -o name,mounted,mountpoint
systemctl --failed
```

The TPM policy binds each disk to this machine and the SHA-256 values of PCRs 4, 7, 8, 9 and 14. These cover the boot path, Secure Boot policy, GRUB measurements, initramfs and shim policy on the tested setup. Hardware and firmware must supply these measurements. The shared signing certificate cannot unlock a disk on another NAS. [TPM measurements](https://www.freedesktop.org/software/systemd/man/latest/systemd-cryptenroll.html) · [RHEL 10 Clevis guidance](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/security_hardening/configuring-automated-unlocking-of-encrypted-volumes-by-using-policy-based-decryption)

A changed bootc deployment, rollback, kernel, firmware, boot arguments, Secure Boot database or motherboard can require the recovery passphrases. Plan console access before upgrades. If a prompt is unexpected, verify the boot environment before entering credentials. With the TPM missing, use the system passphrase first and the matching disk passphrase at each subsequent prompt. Missing required disks can interrupt normal boot.

To rebind after an **intentional, verified** change, first confirm the recovery passphrase for each affected disk. Use `sudo cryptsetup luksDump DEVICE` and `sudo clevis luks list -d DEVICE` to distinguish the manual slot and the Clevis slot. Test the manual slot with `sudo cryptsetup open --test-passphrase --key-slot MANUAL_SLOT DEVICE`. Only after that succeeds, remove the obsolete binding with `sudo clevis luks unbind -d DEVICE -s CLEVIS_SLOT`. Substitute actual device paths and slot numbers. Keep the manual slot. Repeat for affected disks, rerun enrollment on the trusted boot, and verify before rebooting. Do not clear the TPM, delete the recovery slots or reformat disks to fix an unlock failure.

[VM test results](atomic-validation.md#tpm2-unlock-tests)
