# Atomic NAS verification

## Cockpit SELinux alert update for RC4

The [tested build](https://github.com/schieberegister/almalinux-zfs-nas/actions/runs/52290673955) has manifest `sha256:2659c0d35b1ff74b2b8efabe234067cd370528eebb8389a8b0140c57e5ea74d2`. This channel update leaves the RC4 ISO unchanged. It adds `audit`, `setroubleshoot-server` and `setroubleshoot-plugins` to the atomic image.

An encrypted QEMU installation booted from the RC4 embedded manifest listed below. The test staged the new digest with signature enforcement enabled, using the installed publisher key and a local copy of the detached signature. After reboot, the VM reported the expected digest and retained its previous deployment for rollback.

**Plan for console access before updating.** The new deployment needed the test disk's LUKS recovery passphrase. The previous TPM binding failed its policy check on the new boot. See [boot and recovery](tpm-unlock.md#boot-and-recovery) before upgrading. An active `bootc-fetch-apply-updates.timer` can apply an update and reboot automatically.

- UEFI Secure Boot stayed enabled, the project certificate remained enrolled and OpenZFS 2.4.5 loaded. SELinux stayed enforcing. Systemd reported no failed units.
- The audit log recorded a successful daemon start. The `sedispatch` plugin was running. The Cockpit SELinux page was installed and the D-Bus `get_all_alerts` method returned 11 alerts involving `lsblk` and `bootupctl`.
- A separate `sshd -t` check tried to read a deliberately mislabeled temporary configuration in the VM. The audit log recorded the denial and the same D-Bus query returned 12 alerts including the new SSH denial. The test removed the temporary file. The running SSH service stayed active.

For a channel-only update, commit the approved manifest signature under `atomic/signatures` on `main`. Run **Publish signed atomic channel** from `main` with the full tested `sha256:` digest. The workflow verifies the manifest and signature before tagging the digest and updating `:atomic`. ISO releases still use the matching `atomic-v*` Git tag.

## RC4 installation media

The [RC4 ISO build](https://github.com/schieberegister/almalinux-zfs-nas/actions/runs/52152918926) produced a 2,018,951,168-byte offline installer. The archive matched GitHub's recorded SHA-256. All 71 embedded filesystem layers matched the uncompressed layer digests in the [candidate image](https://github.com/schieberegister/almalinux-zfs-nas/actions/runs/52152475446). The post-install hook on the ISO matched the checked-in Kickstart code.

| Artifact | SHA-256 |
|---|---|
| ISO | `089313684e3e87a78c066528d59842dc55f447cfb0ada15ea684381e8d6ae7ae` |
| Registry manifest | `b80a2e2d43b0351d3c70a0d36b829f66ab139217b0fade8d89dc6520c3851194` |
| Embedded manifest | `4006f2c5069f25db168eb6ed6ab8147bd95b579f5cbd2de67920577b13ef7153` |
| Installer and first-boot helper | `01edd54eeda3228e449b00912a0bdbdc9d800685ac5a17caac749c8ab3b2d070` |

A virtual Ventoy 1.1.19 stick listed the new ISO and reached Anaconda's installation summary in UEFI normal mode. This VM already trusted Ventoy and had no target disk.

The full installation ran in a separate x86-64 QEMU VM with UEFI Secure Boot, a persistent software TPM 2.0, a new 40 GiB disk and no Internet access. The project certificate was initially absent. The test selected automatic partitioning, **Encrypt my data** and an administrator account. It supplied the LUKS passphrase only to Anaconda's passphrase and confirmation fields during installation.

- The first installed boot reached login without any disk password input. The embedded manifest matched the running deployment. The finishing service exited successfully, leaving recovery slot 0 and a single TPM2 token in slot 2 with SHA-256 PCRs 4, 7, 8 and 9.
- The test used the installed certificate helper and approved the project certificate using a temporary password in MokManager. After the reboot, the NAS again unlocked automatically. The service replaced the previous token with one in slot 1 covering PCRs 4, 7, 8, 9 and 14, then removed the setup record. `nas-tpm check` verified the key. Both signed ZFS modules loaded, SELinux was enforcing, Cockpit, Samba and NFS were active and the system reported zero failed units.
- A separate `cryptsetup open --test-passphrase` confirmed that the original recovery passphrase still worked in slot 0. Neither test password appeared in the nine archived Anaconda logs. The 18 boot files, crypttab and two saved Kickstart files contained neither the recovery passphrase nor the unsealed TPM key.
- After power-off, the test detached the DVD and added a blank 8 GiB data disk. The system unlocked on cold boot with no input. The tester initialized the new virtual disk as LUKS2, enrolled it separately, created a single-disk ZFS pool and wrote a 1 MiB test file to a child dataset.
- A further unattended reboot opened both disks. The data volume unlocked before ZFS import, the pool came online and the test file passed its SHA-256 check. Both TPM keys verified. Dracut logged a redundant system cryptsetup lookup as in RC3. The journal showed the system unlock job finishing four seconds later. The final boot had zero failed units.

The installer log review reproduced the previous nonfatal diagnostics, including a pre-existing initramfs link and unavailable hardware probes. No package resolution failure appeared. Both successful service runs logged `Nothing to read on input.` during key rotation. In each case the service returned status 0 and the LUKS metadata confirmed removal of the temporary token.

The automated tests cover installer selection, delivery of the recovery passphrase over stdin, preserving the recovery slot, failure to verify a new key, changed tokens and interrupted rotation. Tests of the installer skip conditions use simulated Anaconda requests.

These tests used virtual firmware and drives. They do not establish which measurements a specific AMD fTPM, external bootloader or motherboard will provide. [First-boot security and fallback](tpm-unlock.md#automatic-enrollment-on-rc4)

## RC3 installation media

The [RC3 installer build](https://github.com/schieberegister/almalinux-zfs-nas/actions/runs/52124236633) produced a 2,019,016,704-byte ISO. Its SHA-256 is `b0fa4790c68bd9cd4e226d1b3bddd3d0b1dc8837135f7b67581fd6bf4057f6c7`. The artifact archive matched the digest recorded by GitHub. All 71 embedded filesystem layers matched the uncompressed layer hashes in the [candidate](https://github.com/schieberegister/almalinux-zfs-nas/actions/runs/52107184537) configuration. The ISO and registry use different representations of those same layers.

| Component | SHA-256 |
| --- | --- |
| Registry image | `38417a783ed752e1adce008784108e3a75f7b09db563e36adff9d478ec923076` |
| ISO-embedded manifest and installed first boot | `cf8f514df5d5a3624f089e091a66f024f033f48c06d081092b40f4cacc792312` |
| Installed `/usr/sbin/nas-tpm` | `4c11bb5e2957e33eb5fcb0088ee4d32455200a0b278f6bf2b0e4f7376f67f75c` |

- A virtual Ventoy 1.1.19 UEFI stick listed the new ISO by name. Normal mode reached the Anaconda installation summary. That VM already trusted Ventoy and had no installation target.
- The full installation used the ISO as a virtual DVD in an x86-64 QEMU VM with a new 40 GiB disk, no internet access, UEFI Secure Boot, a persistent software TPM 2.0 and no enrolled NAS module certificate. The operator selected **Encrypt my data**, chose a LUKS passphrase and created an administrator. Anaconda installed the local payload and completed its post-install step. The filtered log review matched the earlier RC2 diagnostics. No missing package or dependency errors appeared.
- The VM booted the encrypted installation. The installed helper matched the signed standalone file without downloading or installing it separately. The offline test required enabling the network profile for persistent SSH access. The tester ran `almalinux-zfs-nas-enroll`, approved the project certificate in MokManager and rebooted. Both signed ZFS modules loaded, ZFS reported 2.4.5, SELinux was enforcing and systemd reported zero failed units.
- After shutting down and detaching the DVD, the tester added a blank 8 GiB virtual disk, initialized it as LUKS2 and used the installed `nas-tpm` to enroll both system and data disks and create a single-disk ZFS pool. After an unattended reboot, the boot ID changed, both TPM slots verified and the system reported a running state. The journal showed data unlock completing before ZFS import. The pool was online and a file in its child dataset still matched its SHA-256. Cockpit, NFS and Samba were active.
- Dracut logged a redundant systemd cryptsetup unit lookup during early boot. The corresponding system unlock job finished three seconds later. The final boot had zero failed units. A scan of 18 boot files and crypttab found neither test passphrase nor either unsealed Clevis key. The helper does not put a disk secret into the installation media.

The firmware and drives were virtual. RC3 did not change motherboard settings or enroll a TPM during installation. A physical AMD fTPM and real USB media were outside the test.

## RC2 verification

The updated image is `sha256:8fd8aeb61d0b460df0c462102e08ef70f014e1951e1caf6547f76622ec3b7274`. The [candidate workflow](https://github.com/schieberegister/almalinux-zfs-nas/actions/runs/52089184934) passed strict bootc lint, package checks and the shared module signer checks.

## TPM2 unlock tests

The [signed standalone helper](tpm-unlock.md) was exercised on an isolated QEMU copy of the encrypted RC2 deployment with OVMF Secure Boot, a persistent software TPM 2.0, the enrolled project certificate, SELinux enforcing and disposable virtual disks. The guest verified the helper downloaded from GitHub using its installed project public key. Its SHA-256 was `4c11bb5e2957e33eb5fcb0088ee4d32455200a0b278f6bf2b0e4f7376f67f75c`.

| Test | Result |
|---|---|
| Unattended unlock | The system LUKS2 mapping provided the LVM root and swap. A second LUKS2 mapping exposed a ZFS member. An unattended reboot imported the pool, mounted its dataset and returned the original SHA-256 for a 1 MiB random file. |
| Recovery | With the TPM removed, the console required the system passphrase and then the separate data passphrase. The pool file passed the same checksum test. Enrollment without a TPM refused to proceed. Restoring the original TPM allowed unattended cold boot again. |
| Additional data disk | The helper enrolled another LUKS2 disk, created a second single-disk pool on its mapper and verified both imported pools on repeat enrollment. The two data disks and OS each retained two slots and one Clevis token. An unencrypted partition and duplicate device arguments were rejected without changing crypttab. |
| Final boot | Journal timestamps showed both data unlocks finishing before cached ZFS import and dataset mounting. Both pools were online, the checksum matched and all three datasets were mounted. Samba, NFS and Cockpit were active. The system reported zero failed units. |
| Boot artifacts | The installed initramfs matched the generic image initramfs byte for byte. A scan of 19 boot files including EFI files and of crypttab found none of the test recovery phrases or the three Clevis unlock keys. |
| Changed measurement | The original policy unsealed all three keys. Extending SHA-256 PCR 8 with a synthetic event in the software TPM caused all three subsequent unseal attempts to fail the TPM policy check. The already mounted file remained readable. The policy controls unlocking at boot, without revoking access on a running host. |

During development a cached import referred to detached test disks. That cache was set aside in this disposable VM before creating the encrypted pools. Early tests also showed failed attempts to reuse a system password on a data disk and an attempt to close a mapping still held by ZFS during shutdown. The final data entries use `password-cache=no,x-initrd.attach`. Those errors did not recur. On this headless RC2 installation dracut logged a redundant cryptsetup unit lookup, and the password agent tried to stop absent Plymouth units. The corresponding systemd unlock jobs succeeded. Early initramfs RPC warnings did not prevent the host NFS service starting.

The tests cover the standard atomic layout and two single-disk pools. AMD firmware, the physical NAS, multi-drive redundancy, boot changes requiring re-enrollment and unlocking native ZFS encryption roots were outside this test. The published RC2 ISO and release channel remain unchanged.

## Cockpit pool creation on a read-only OS

A QEMU clone of the encrypted RC1 installation used two disposable 8 GiB virtual disks. Secure Boot was enabled and the existing NAS module certificate was enrolled.

1. On RC1, the default ZFS creation command returned exit status 1 and reported that it could not create `/qaold` on a read-only filesystem. The pool was already online with its filesystem unmounted. Setting `mountpoint=/var/srv/zfs/qaold` mounted the existing pool. A child dataset inherited the path and stored a marker file.
2. The VM staged the signed RC2 candidate through bootc with signature policy enforcement, rebooted and unlocked the OS disk. The original pool retained its GUID and its marker file. The OS root remained read-only.
3. In an authenticated Cockpit session with administrative access, the 45Drives **Create Storage Pool** wizard selected the second virtual disk and requested an initial filesystem named `media`. The review screen displayed `/var/srv/zfs/qatank`. The submitted command included `-m /var/srv/zfs/qatank`. ZFS reported both `qatank` and `qatank/media` mounted. The child inherited its parent's mountpoint. A marker was written to the child and snapshotted.
4. An SMB read initially failed because the mounted pool root had the SELinux label `unlabeled_t`. Restoring the default context of the pool root and assigning the Samba context to the shared dataset allowed an authenticated read. The same bytes were read back over NFSv4.2 with an explicit export root. Both clients used loopback. [Share setup](../atomic/README.md#sharing-a-dataset-with-samba)
5. After setting a persistent Samba file-context rule and rebooting again, both pools imported with their original GUIDs. All four filesystems mounted automatically. The child marker still matched the snapshot. The test recreated the loopback shares and repeated both readbacks successfully with SELinux enforcing and zero failed systemd units.

A separate RC1 VM tracking `ghcr.io/schieberegister/almalinux-zfs-nas:atomic` ran `sudo bootc upgrade --check` after publication. It reported the exact RC2 digest and six new layers totaling 203.4 MB. The upstream base version is identical for both candidates. Use the digest in `sudo bootc status` to distinguish the deployments.

## RC2 installation media

The [offline installer build](https://github.com/schieberegister/almalinux-zfs-nas/actions/runs/52089520638) produced a 2,018,988,032-byte ISO with SHA-256 `6e7197b948a519e7eef03ea6ce4df64655d2ab809e2776a3ea866c1d121a675d`. The downloaded artifact matched GitHub's SHA-256. The ISO embedded OCI manifest `sha256:775f860b8aa8060a3255b6cef431ad6e2afb3e165b520d9d933ecec6928a10ea` had the same configuration digest as the signed candidate. All 71 decompressed layer hashes matched that configuration.

A separate VM booted this ISO with public network access blocked, a blank 40 GiB disk and a copy of the test firmware with the shared certificate enrolled. Anaconda installed the embedded image with automatic encrypted partitioning and a local administrator. The installation completed and restarted normally. After LUKS unlock, the VM booted the embedded digest, tracked the public atomic channel and loaded ZFS 2.4.5 with Secure Boot enabled. Both updated Cockpit assets and the writable parent directory were present. Cockpit, SMB and NFS were active, SELinux was enforcing and systemd reported zero failed units. The reviewed Anaconda log messages matched the RC1 repeat test below.

# Atomic NAS v1 RC1 verification

On December 27, 2026, the image was built from the official AlmaLinux 10 bootc base pinned at `sha256:1006130a05d9cee08e07d25bebeacdd708d1f94281f09f7a1211436fe520cfcf`. The target was x86_64-v3. The released OCI manifest is `sha256:ae776bc7f76233ba59b17a802b66aa5daecc5e3de8df3cfee29640a213b51036`. It passed `bootc container lint --fatal-warnings`.

## Installation media

The offline Anaconda ISO is 2,018,963,456 bytes. Its SHA-256 is `2f870993d759118e5944d3f6194e12f4df903ec871b6825bfb8a680fc75da043`. A separate QEMU VM booted a virtual Ventoy 1.1.19 UEFI USB stick. Ventoy listed the ISO by filename in its menu, and normal mode reached Anaconda's Installation Summary with no network adapter. This smoke test used firmware that already trusted Ventoy. [ISO build](https://github.com/schieberegister/almalinux-zfs-nas/actions/runs/52065509583)

A clean QEMU x86_64 VM then booted the release ISO directly as a virtual DVD with UEFI Secure Boot, blocked internet access and one blank 40 GiB disk. The operator selected automatic partitioning with encryption, set the disk passphrase and created the `nascheck` administrator. The installer used its embedded OCI payload without asking for a mirror or a software selection. Anaconda reported a successful installation and ran the expected post-install step. In this first test the operator ejected the virtual DVD before Anaconda had exited. The live installer then hit an I/O error loading its shutdown tools and required a VM reset.

A repeat installation used another blank 40 GiB disk and kept the virtual DVD attached through **Reboot System**. This repeat used UEFI Setup Mode with Secure Boot disabled. Anaconda completed, the VM restarted normally from the installed disk and accepted the LUKS passphrase. The installed administrator logged in, SELinux was enforcing, Cockpit, SMB and NFS were active and systemd reported zero failed units. Both installations produced the same deployment checksum.

The ISO's embedded OCI manifest is `sha256:218225f94aa05a96ebfea9f4a8292884f8f214478fd64892195e210b90141cc1`. The image builder repackaged the layers. Its configuration digest is identical to the signed registry image, and all 71 decompressed filesystem layers were independently hashed from the ISO and matched the registry configuration's ordered layer hashes. On first boot, `bootc status` reported the embedded digest and the update source `ghcr.io/schieberegister/almalinux-zfs-nas:atomic`.

The ISO-installed VM booted from the encrypted OS disk after the passphrase was entered, and the administrator could use sudo. A second independent MokManager enrollment used the same project certificate as the to-disk test below. Secure Boot remained enabled, both modules were already loaded, the kernel and userspace reported ZFS 2.4.5, SELinux was enforcing, and systemd reported zero failed units.

The installed copy of Anaconda's logs was reviewed. The live installer reported an unavailable `auditctl`, an existing initramfs symlink, and failed probes for multipath, iSCSI firmware, hardware management, accelerated graphics and optional kernel drivers. The payload and post-install scripts completed. In the offline test, the Ethernet profile was initially disconnected. Enabling autoconnect on the selected NetworkManager profile and activating it provided DHCP and SSH access.

After enabling networking, the ISO-installed system also rejected an unsigned registry build with a plain `bootc switch` using the default installation policy. It reported “A signature was required, but no signature exists” and left no staged deployment.

After publication, the Secure Boot ISO installation ran an ordinary `sudo bootc upgrade` against the public `:atomic` channel. It staged `sha256:ae776bc7f76233ba59b17a802b66aa5daecc5e3de8df3cfee29640a213b51036`, rebooted into that exact digest, retained the installation-media deployment as rollback and loaded ZFS with its existing project enrollment. Secure Boot remained enabled and systemd reported zero failed units.

The anonymous release download returned the expected ISO 9660 identifier. GitHub's published size and digest matched all four local artifacts. Anonymous registry reads returned the tested manifest for both `:atomic` and `:atomic-v1-rc1`.

## Installed system, Secure Boot and rollback

A fresh AlmaLinux VM provisioned an empty 32 GiB disk with `bootc install to-disk`. A separate QEMU VM then booted that disk with UEFI Secure Boot. The initial QA deployment used manifest `sha256:a9f873bc287a77ded3c7148ac9aa82dae2a6c1e0a76c47192d719f588b74f783`. Its firmware already trusted the distribution shim. The project module certificate was initially unenrolled.

| Check | Result |
| --- | --- |
| Image identity | AlmaLinux 10.3, bootc 1.17.1 and kernel `6.12.0-264.29.1.el10_3.x86_64`. The deployed OS root was read-only. SELinux was enforcing. |
| Before enrollment | `mokutil --sb-state` reported Secure Boot enabled. A manual ZFS load was rejected by the kernel. Cockpit, SMB and NFS were active, with zero failed units. |
| Project certificate | `almalinux-zfs-nas-enroll` requested the public project certificate. The VM approved it in MokManager. After reboot, `mokutil --test-key` confirmed enrollment and `spl` and `zfs` were already loaded with signer `AlmaLinux ZFS NAS project module signing`. |
| NAS software | OpenZFS 2.4.5 userspace and kmod matched. Cockpit responded on 9090 and listed Storage and the 45Drives plugins. The Python binding enumerated the test pool. |
| Data services | A file on an AES-256-GCM dataset matched its snapshot after unloading and reloading the encryption key. An authenticated SMB read and an NFSv4.2 read returned the same bytes. NFSv4.2 used a client-restricted `fsid=0` parent export. Using ordinary absolute export paths without an explicit NFSv4 root returned “No such file or directory” in this VM. |
| Signed update | `bootc switch --enforce-container-sigpolicy` staged the release digest from the public GitHub registry. The VM rebooted into that exact image. The same firmware enrollment loaded both modules, and a cached pool imported on boot. Its encrypted dataset reopened with its existing key. NAS readback checks also passed on this deployment. |
| Unsigned update | The NAS refused a separately published candidate from the same GitHub registry with “A signature was required, but no signature exists.” No deployment was staged. |
| Rollback | `bootc rollback` and a reboot selected the previous digest. The enrolled certificate, encrypted pool contents, and test files in both `/etc` and `/var` survived. |

The share clients ran on loopback. The pool used a disposable virtual backing file. The firmware test exercised module trust and the update test exercised OCI release trust separately.
