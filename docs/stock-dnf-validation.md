# Stock AlmaLinux DNF verification

On December 26, 2026, a fresh x86_64 QEMU VM started from the AlmaLinux 10.3 GenericCloud image on a new writable disk overlay. It initially had no OpenZFS, Cockpit ZFS plugin or Samba server. This test used the public GitHub URLs and stock AlmaLinux repositories. CRB was explicitly disabled for the install transaction; the full EPEL, 45Drives and OpenZFS repositories were not added.

| Check | Result |
| --- | --- |
| Repository bootstrap | Downloading the published `.repo` file worked. `dnf config-manager --add-repo` produced an identical configuration in a separate temporary repository directory. |
| Trust and dependency resolution | DNF imported the expected signing keys, accepted the signed metadata and RPMs, and completed its transaction check and transaction test. The complete transaction had 167 entries, including updated kernel components. |
| Stock setup | `dnf install almalinux-zfs-nas` installed the project metapackage. Two consecutive runs of `almalinux-zfs-nas-setup` succeeded. The offline installed-system dependency check returned success. |
| Initial boot kernel | The cloud image started on `6.12.0-264.24.1.el10_3.x86_64`. OpenZFS 2.4.5 loaded and Cockpit returned its health response. The Python binding enumerated the test pool. |
| File services | A file on an AES-256-GCM ZFS dataset matched its snapshot after unloading and reloading the dataset key. An authenticated SMB download and an NFSv4.2 mount/read produced matching bytes. The pool and shares were temporary. |
| UEFI Secure Boot | The same installed disk booted `6.12.0-264.29.1.el10_3.x86_64` with Secure Boot enabled. With no machine key enrolled, ZFS deferred loading and the VM reported zero failed systemd units. |
| Stock-path enrollment | `almalinux-zfs-nas-enroll` obtained the matching signed kmod RPM, used the installed kernel-devel signing tool, and requested enrollment. The new key was approved in the virtual firmware. On the next boot the key was enrolled and both `spl` and `zfs` were already loaded before an interactive administrator login. Both modules reported the machine signer. |
| Final state | SELinux was enforcing. Cockpit, Samba, NFS and the ZFS loader were active. The encrypted dataset, SMB and NFS readbacks passed again under Secure Boot. The dependency check succeeded and zero failed systemd units were listed. |

The share clients ran on the guest’s loopback interface. This verifies the server, authentication and filesystem data path. LAN firewalls, physical storage hardware and TPM auto-unlock require testing on the target NAS. The ISO installation used a separate fresh VM and is covered in the [offline installer report](rc1-iso-validation.md).

## Cockpit partition manager

On December 27, 2026, an isolated copy of the enrolled stock NAS VM started with the original RC1 metapackage and a separate blank 512 MiB virtual disk. Installing `cockpit-storaged` from AlmaLinux AppStream added **Storage** alongside **45Drives ZFS** in Cockpit.

In a browser, the test signed in as an administrator, selected the disk by serial number, initialized GPT, and created and mounted a 128 MB ext4 partition. The guest confirmed the filesystem label, mount source and file readback. The browser then unmounted and deleted the test partition. Cockpit showed the disk’s full capacity as free space again.

The test removed the standalone Storage package and ran `sudo dnf --refresh upgrade almalinux-zfs-nas` against the public GitHub repository. DNF upgraded the original metapackage to `5-0.1.rc1.1.el10` and installed `cockpit-storaged-366.2-1.el10_3` as a dependency. Cockpit listed Storage and 45Drives ZFS, the dependency check passed, and the guest still reported Secure Boot enabled, matching OpenZFS 2.4.5 userspace and module versions, and active Cockpit, SMB and NFS services.
