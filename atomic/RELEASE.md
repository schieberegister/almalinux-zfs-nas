**RC4 enrolls the encrypted system disk in TPM2 during installation.** On supported systems the first boot can complete without asking for your disk passphrase. The installer works offline. Your recovery passphrase still works if automatic unlock fails.

### New installation

1. [Verify the ISO and signed checksum](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc4/atomic/README.md#install-the-atomic-iso). Enable UEFI Secure Boot and TPM 2.0 in firmware before starting the installer.
2. Select your dedicated OS disk, **Automatic** partitioning and **Encrypt my data**. Set a recovery passphrase and keep a protected offline copy. Set up an administrator. Keep the installation media connected until the firmware restarts, then boot the installed OS directly.
3. Run `sudo almalinux-zfs-nas-enroll` if the project certificate needs approval. Choose a temporary password, reboot, select **Enroll MOK → Continue → Yes**, enter that temporary password and reboot. The shared certificate SHA-256 is `6F:E6:60:75:02:36:8F:79:1C:F1:19:CF:7E:20:D5:24:1F:2B:87:D0:CF:C3:C1:33:3B:87:D4:74:15:27:09:1D`.
4. Verify with `sudo nas-tpm check`. Use the [encrypted pool procedure](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc4/docs/tpm-unlock.md#new-zfs-data-disks) for additional ZFS drives. The ordinary Cockpit wizard can create plaintext pools.

**First-boot security.** Keep control of the NAS and boot media throughout setup. The temporary TPM key initially depends on firmware and Secure Boot measurements. It cannot detect a changed initramfs during this step. The installed OS replaces this key after checking its own boot measurements and includes the MOK state once the certificate is enrolled. For manual unlock until all measurements can be enforced, use the [installer option `nas.tpm=manual`](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc4/docs/tpm-unlock.md#automatic-enrollment-on-rc4). EFI, boot files and LUKS headers remain readable.

### Existing systems

An encrypted RC3 installation can stay in place. After certificate approval, run `sudo nas-tpm enroll`, then `sudo nas-tpm check`. Enter the recovery passphrase once for each new volume. Upgrading with `sudo bootc upgrade` and rebooting leaves existing keys in place. Keep console access and recovery passphrases available. Boot changes may require [re-enrollment](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc4/docs/tpm-unlock.md#boot-and-recovery).

The ISO SHA-256 is `089313684e3e87a78c066528d59842dc55f447cfb0ada15ea684381e8d6ae7ae`. [VM verification](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc4/docs/atomic-validation.md) · [Atomic NAS guide](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc4/atomic/README.md) · [Experimental AlmaLinux bootc base](https://github.com/AlmaLinux/bootc-images)
