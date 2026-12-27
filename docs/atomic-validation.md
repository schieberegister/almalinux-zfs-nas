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
