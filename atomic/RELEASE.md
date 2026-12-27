Cockpit's **Create Storage Pool** wizard now mounts new pools at `/var/srv/zfs/<pool>` on AlmaLinux 10.3 bootc. The wizard shows the mountpoint before you click **Finish**. Child filesystems inherit the path.

**Already on atomic RC1?** Run `sudo bootc upgrade`, then reboot and sign back into Cockpit. If creation previously failed with a read-only mount error, check `sudo zpool list` before retrying. The pool may already be online. [Recover its mountpoint](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc2/atomic/README.md#recover-a-pool-after-a-read-only-mount-error)

Every NAS uses the same public module-signing certificate. Enroll it once in MokManager for Secure Boot. Its SHA-256 fingerprint is `6F:E6:60:75:02:36:8F:79:1C:F1:19:CF:7E:20:D5:24:1F:2B:87:D0:CF:C3:C1:33:3B:87:D4:74:15:27:09:1D`.

For a fresh x86_64-v3 installation, download the ISO and the matching signed checksum. Install onto a dedicated OS disk. [Installation, enrollment and migration](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc2/atomic/README.md) · [Sharing a dataset with Samba](https://github.com/schieberegister/almalinux-zfs-nas/blob/atomic-v1-rc2/atomic/README.md#sharing-a-dataset-with-samba)

The ISO SHA-256 is `6e7197b948a519e7eef03ea6ce4df64655d2ab809e2776a3ea866c1d121a675d`. The update channel is `ghcr.io/schieberegister/almalinux-zfs-nas:atomic`. AlmaLinux labels the upstream bootc base experimental. [VM verification results](https://github.com/schieberegister/almalinux-zfs-nas/blob/main/docs/atomic-validation.md) · [Upstream base](https://github.com/AlmaLinux/bootc-images)
