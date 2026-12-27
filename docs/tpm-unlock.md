# Automatic TPM2 unlock for the system and ZFS

**New RC4 installations** can [enroll the OS disk in the installer](#automatic-enrollment-on-rc4). **Existing encrypted systems** keep their keys through image upgrades. RC3 includes the helper. Complete [the prerequisites](#before-enrollment), then [enroll and verify](#enroll-and-verify) once. On RC2, use the [standalone helper](#install-the-signed-helper-on-rc2) or upgrade the system first.

The standard encrypted installation puts the OS, persistent state and swap in one LUKS2 container. Each ZFS member gets a separate LUKS2 container. That protects pool labels, dataset names, metadata and file contents on the data drives. The TPM unlocks the disks before ZFS imports its pools. The administrator still needs to log in.

**What stays readable** — The EFI system partition, `/boot`, partition tables and LUKS headers are readable. The LUKS header holds a TPM-protected Clevis token. No plaintext key file is installed. Secrets necessarily exist in memory while the NAS is running. Automatic unlock also means someone with the complete NAS can boot it in its trusted configuration. Use strong administrator credentials, restrict remote access and protect the chassis.

## Automatic enrollment on RC4

Enable the AMD fTPM or another TPM 2.0 and UEFI Secure Boot **before** starting the verified ISO. Select only your OS disk, use automatic partitioning, check **Encrypt my data** and set a recovery passphrase. Keep an offline copy. Leaving the box unchecked installs an unencrypted system. The installer never selects or formats extra drives for TPM unlock.

Anaconda supplies the recovery passphrase through a private pipe during setup. Clevis adds a random unlock key sealed to this machine's TPM. The passphrase stays available in its original recovery slot. The installer adds no plaintext key file. The project certificate is shared across NAS machines. Disk keys are specific to each volume.

**Keep the machine, firmware settings and boot media under your control until provisioning finishes.** The ISO and installed system have different boot measurements. For the first boot the temporary key is bound to firmware, option ROMs and Secure Boot policy. This stage does **not** check the installed bootloader, kernel command line or initramfs. Other boot media with matching measurements or an altered initramfs could expose the volume during this window. To require manual unlock until all measurements can be enforced, append `nas.tpm=manual` to the installer kernel command line and use [manual enrollment](#enroll-and-verify) after certificate approval.

| When | SHA-256 PCRs | What to do |
|---|---|---|
| At the end of installation | 0, 2, 7 | Reboot straight into the installed OS. Leave the firmware settings unchanged. |
| First installed boot with certificate approval pending | 4, 7, 8, 9 | Run `sudo almalinux-zfs-nas-enroll`, reboot and [approve the project certificate](../atomic/README.md#shared-secure-boot-certificate). Use the temporary MOK password. |
| Boot with the project certificate enrolled | 4, 7, 8, 9, 14 | Run `sudo nas-tpm check`. If the certificate was already enrolled, the system goes directly to this policy on first boot. |

`nas-tpm-finish.service` verifies each new key against the encrypted volume before removing the previous installer binding. During setup, `/etc/nas-tpm-install.json` records the LUKS UUID, slot, policy and token fingerprint. The service removes this file when enrollment finishes. Leave the NAS under supervision if that service fails. Review the status before rebooting again.

```bash
sudo journalctl -b -u nas-tpm-finish.service --no-pager
sudo mokutil --test-key /usr/share/almalinux-zfs-nas/nas-module.der
sudo nas-tpm check
```

An early passphrase prompt may disappear while Clevis is working. If it persists, verify the boot environment before using your recovery passphrase. Firmware settings, alternate boot media or changes to measured files can affect unlock. Missing TPM2, disabled Secure Boot, custom storage and manual mode skip automatic setup. For an encrypted disk without any TPM binding, use [manual enrollment](#enroll-and-verify) after resolving the prerequisites. If the service failed with an installer binding present, inspect the journal and [check recovery access](#boot-and-recovery) before changing any slots. After fixing the cause, retry with `sudo systemctl restart nas-tpm-finish.service` on a trusted boot. Never delete recovery slot 0 to repair installation.

Automatic provisioning covers only the newly installed system volume, including swap in the standard layout. Use [the data disk procedure](#new-zfs-data-disks) for additional ZFS members.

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

Skip this section on RC3 and later. On RC2, either upgrade the atomic deployment or install the standalone helper from this pinned revision. These commands check the signature against the public key in the installed image. For this standalone installation only, substitute `sudo /etc/nas-tpm` for `sudo nas-tpm` in the examples below.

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

The installed tool is `/usr/sbin/nas-tpm`. For a system with existing imported pools on standard `/dev/mapper/luks-<UUID>` mappings, run the commands below. The same commands cover a system before any data disks are installed.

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
