**RC3 includes TPM2 unlock for the system and ZFS disks.** Both setup commands are installed with the OS. The installer uses a local copy of the atomic image and works offline.

### New installation

1. Download the ISO and the matching signed checksum. [Verify the download](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc3/atomic/README.md#install-the-atomic-iso).
2. Enable UEFI Secure Boot and TPM 2.0 in firmware. Choose your dedicated OS disk, select **Encrypt my data** and save the recovery passphrase offline. Keep the installation media connected until the firmware restarts.
3. On the installed NAS, run `sudo almalinux-zfs-nas-enroll`. If it requests a temporary password, complete **Enroll MOK → Continue → Yes** at the next boot. The public certificate is common to all machines. Its SHA-256 fingerprint is `6F:E6:60:75:02:36:8F:79:1C:F1:19:CF:7E:20:D5:24:1F:2B:87:D0:CF:C3:C1:33:3B:87:D4:74:15:27:09:1D`.
4. Run `sudo nas-tpm enroll`, then `sudo nas-tpm check`. The keys are bound to that machine's TPM. Repeat the check after reboot. For additional drives, use the [encrypted pool instructions](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc3/docs/tpm-unlock.md#new-zfs-data-disks).

Encryption still requires selecting it during installation. A plaintext pool needs separate migration. The standard Cockpit pool wizard can create unencrypted pools. EFI, boot files and LUKS headers remain readable.

### Existing atomic systems

You can keep your installation. With console access and all recovery passphrases available, run `sudo bootc upgrade` and reboot to activate the signed update. Boot changes may require [re-enrollment](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc3/docs/tpm-unlock.md#boot-and-recovery). RC2 installations that already have the standalone helper can use the built-in `/usr/sbin/nas-tpm` after the update.

The ISO SHA-256 is `b0fa4790c68bd9cd4e226d1b3bddd3d0b1dc8837135f7b67581fd6bf4057f6c7`. [VM verification](https://github.com/schieberegister/almalinux-zfs-nas/blob/main/docs/atomic-validation.md) · [Atomic NAS guide](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc3/atomic/README.md) · [Experimental AlmaLinux bootc base](https://github.com/AlmaLinux/bootc-images)
