# AlmaLinux 10.3 NAS r5 RC1 verification

The x86_64 ISO completed an offline graphical installation from a virtual Ventoy USB onto a blank 40 GiB disk in QEMU. The installer used its embedded package repository. Internet access was blocked. The virtual UEFI firmware trusted Ventoy and had Secure Boot enabled. A second VM booted the ISO directly as a USB device with its network adapter removed and reached disk and account setup.

| Check | Observed result |
| --- | --- |
| Image identity | 2,119,065,600 bytes. SHA-256 `2c9b32ae5ea837787a284c9593632174167bfe20f2992c17c1615c905b9dce5a`. The ISO on the Ventoy stick matched the file in Downloads. The embedded media check passed. All 800 RPMs and the installer image checksums matched their manifests. |
| Installation summary | The disk prompt read **Confirm the OS disk, then click Done**. Anaconda hid the installation source and software selection controls. The test selected the OS disk and encryption, created an administrator, and configured the isolated network. |
| Package installation | DNF resolved 465 packages with an empty validation error and warning list. The transaction check and transaction test passed. The installed system passed a second offline dependency check. |
| Locale and manual pages | The installed system used `en_US.UTF-8`. The manual-page index was populated and `whatis ls` returned a result. |
| First boot | The system booted with the USB removed and unlocked its LUKS2 root disk using the test passphrase. Secure Boot was enabled and SELinux was enforcing. The ZFS loader skipped cleanly while the new machine had no enrolled signing key. |
| Enrollment | The first administrator login signed the ZFS modules. After approval in MokManager and a reboot, both `spl` and `zfs` were loaded with the new machine's signer before the next interactive administrator login. |
| NAS operation | Cockpit returned its health response. The 45Drives Python binding saw a temporary OpenZFS 2.4.5 pool. An AES-256-GCM dataset and snapshot retained their contents after unloading and reloading the key. An authenticated SMB read and an NFSv4.2 read returned byte-identical data. The test removed the temporary pool and shares. |

## Log review

Anaconda logged successful completion of all 17 installation stages. Its completed installer snapshot had zero failed systemd units and no Anaconda traceback file. The driver-maintenance notices for cnic and bnx2i accounted for four critical-priority journal entries. Twelve error-priority entries came from optional KVM and watchdog module probes, virtual graphics driver lookups, and rsyslog checking for two log files before they existed. The manual-page refresh service ran successfully. A host-side test script retried a click on the network panel after the installer layout moved.

The installed system had zero failed units and zero error-or-higher journal entries on its first boot and after the enrollment and NAS tests. The enrolled boot still had 25 warning-priority records, including NFS domain fallback and virtual CPU messages. Both share readback checks used the installed guest's loopback interface.

The hardware-specific test boundary was QEMU with UEFI Secure Boot. The encrypted disk used passphrase unlock throughout. AMD firmware TPM enrollment and physical NAS hardware were outside this test. The installed 45Drives Cockpit plugins carry EL9 package tags and the Python binding is a local EL10 build.
