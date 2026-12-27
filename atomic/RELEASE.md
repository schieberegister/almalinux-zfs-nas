A headless, image-based AlmaLinux 10.3 NAS for x86_64-v3. The OS, OpenZFS 2.4.5, Cockpit Storage, 45Drives plugins, Samba and NFS update as one bootc deployment.

Every NAS uses the same public module-signing certificate. Enroll it once in MokManager for Secure Boot. Its SHA-256 fingerprint is `6F:E6:60:75:02:36:8F:79:1C:F1:19:CF:7E:20:D5:24:1F:2B:87:D0:CF:C3:C1:33:3B:87:D4:74:15:27:09:1D`.

Download the ISO and the matching signed checksum. Install onto a dedicated OS disk. Existing RC1 NAS owners should review the data-pool and key recovery steps before migration. [Installation, shared-key enrollment and migration](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc1/atomic/README.md)

The ISO SHA-256 is `2f870993d759118e5944d3f6194e12f4df903ec871b6825bfb8a680fc75da043`. The update channel is `ghcr.io/schieberegister/almalinux-zfs-nas:atomic`. AlmaLinux labels the upstream bootc base experimental. [VM verification results](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc1/docs/atomic-validation.md) · [Upstream base](https://github.com/AlmaLinux/bootc-images)
