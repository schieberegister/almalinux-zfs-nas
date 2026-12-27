# AlmaLinux ZFS NAS

The current NAS installer is **AlmaLinux Atomic ZFS NAS v1 RC4**, a headless AlmaLinux 10.3 bootc system for x86_64-v3. The OS kernel, OpenZFS, 45Drives Cockpit plugins, Cockpit Storage, Samba and NFS update as one image. Every atomic NAS enrolls the same public Secure Boot module certificate. [Atomic installation and migration guide](atomic/README.md) · [Atomic release and ISO](https://github.com/schieberegister/almalinux-zfs-nas/releases/tag/atomic-v1-rc4) · [Current ISO manifest](installer/latest.json)

**Existing atomic installations** can update with `sudo bootc upgrade` and a reboot. If you already use TPM unlock, have console access and the disk recovery passphrases ready before any update. A boot change can require [re-enrollment](docs/tpm-unlock.md#boot-and-recovery). New ZFS pools mount at `/var/srv/zfs/<pool>`. If a previous attempt reported a read-only filesystem, check `sudo zpool list` before retrying. [Recover a pool after a mount error](atomic/README.md#recover-a-pool-after-a-read-only-mount-error)

**RC4 enrolls the system disk during installation.** Enable TPM2 and UEFI Secure Boot first. Choose automatic partitioning and **Encrypt my data**, then save the recovery passphrase offline. Keep the NAS and boot media under your control through first boot. The initial TPM policy covers firmware and Secure Boot. The installed system replaces it with a policy covering the installed boot files. [Approve the ZFS certificate](atomic/README.md#shared-secure-boot-certificate) once, then run `sudo nas-tpm check`. [First-boot security, manual enrollment for existing systems and separate ZFS disks](docs/tpm-unlock.md)

## Conventional AlmaLinux installations

The conventional installer and the signed DNF repository below support existing RC1 NAS machines and stock AlmaLinux 10.3 systems. If you are moving a conventional NAS to atomic, follow the [OS disk migration procedure](atomic/README.md#moving-an-existing-nas).

**Conventional installer (r5 RC1).** [Download the ISO](https://github.com/schieberegister/almalinux-zfs-nas/releases/download/r5-rc1/AlmaLinux-10.3-45Drives-NAS-Secure-Boot-r5-rc1-x86_64.iso) · [Checksum](https://github.com/schieberegister/almalinux-zfs-nas/releases/download/r5-rc1/AlmaLinux-10.3-45Drives-NAS-Secure-Boot-r5-rc1-x86_64.iso.sha256) · [Release and sources](https://github.com/schieberegister/almalinux-zfs-nas/releases/tag/r5-rc1)

| Starting point | Use this path |
| --- | --- |
| A blank OS disk, or an offline installation | [Install the ISO](#install-the-iso). Anaconda reads the packages from the installation media. |
| An existing AlmaLinux 10.3 system | [Install with DNF](#install-with-dnf). The existing OS, partitioning and data stay in place. |
| A NAS already running this RC1 ISO | For the partition manager, [add Cockpit Storage](#manage-disk-partitions-in-cockpit) from AlmaLinux AppStream. To make the project’s online packages available as well, follow the repository-add step below. |

## Install with DNF

Use an x86_64 AlmaLinux 10.3 host with its distribution repositories enabled and HTTPS access to GitHub and the AlmaLinux mirrors. Check the starting system with `cat /etc/almalinux-release` and `uname -m`. The online repository supplements AlmaLinux with the NAS packages. DNF resolves ordinary system dependencies from the distribution.

**1. Add the repository.** Run this on the NAS.

```bash
sudo curl --fail --location --show-error \
  https://raw.githubusercontent.com/schieberegister/almalinux-zfs-nas/main/repository/almalinux-zfs-nas.repo \
  --output /etc/yum.repos.d/almalinux-zfs-nas.repo
```

Alternatively, use DNF for both steps. This installs the configuration plugin if needed and adds the identical repository file.

```bash
sudo dnf install dnf-plugins-core
sudo dnf config-manager --add-repo https://raw.githubusercontent.com/schieberegister/almalinux-zfs-nas/main/repository/almalinux-zfs-nas.repo
```

**2. Install the complete stack.** On the first transaction, compare DNF’s key fingerprints with the [signing keys](#repository-trust-and-package-sources) below. DNF can prompt separately for metadata and RPM verification.

```bash
sudo dnf install almalinux-zfs-nas
sudo almalinux-zfs-nas-setup
```

The integration package pulls in Cockpit Storage, the 45Drives plugins, the Python binding, OpenZFS userspace and kmod, Samba client and server, NFS utilities, and module-signing dependencies. The setup command enables the Cockpit socket, SMB, NFS and the ZFS loader. It activates Samba’s registry backend for shares defined through Cockpit and prepares the Cockpit exports file. You can rerun it. On a stock Samba configuration it saves the original as `/etc/samba/smb.conf.before-almalinux-zfs-nas`. If it detects an existing custom configuration, it tells you how to add `include = registry` to `[global]` yourself.

**3. Finish boot and network setup.** With Secure Boot enabled, follow [Enroll the ZFS signing key](#enroll-the-zfs-signing-key). If DNF installed a new kernel, check the module for the default boot kernel before rebooting. Allow the desired services on your trusted network, then [open Cockpit](#connect-to-cockpit-and-configure-shares). Installation leaves pool creation, dataset keys, share permissions and firewall scope to the administrator.

## Install the ISO

These steps apply to the conventional r5 RC1 image. Its [versioned manifest](https://raw.githubusercontent.com/schieberegister/almalinux-zfs-nas/r5-rc1/installer/latest.json) gives the download URL, byte count and SHA-256.

1. Download the ISO and the matching `.sha256` file from the same release. Put both in one directory and run the following command there.

   ```bash
   sha256sum -c AlmaLinux-10.3-45Drives-NAS-Secure-Boot-r5-rc1-x86_64.iso.sha256
   ```

   On macOS use `shasum -a 256 -c` with that checksum file. The RC1 digest is `2c9b32ae5ea837787a284c9593632174167bfe20f2992c17c1615c905b9dce5a`.

2. For Ventoy, copy the **ISO file itself** to the stick’s data partition, select it in the Ventoy menu, and choose **Normal mode**. For a dedicated installer stick, write the image with a USB imaging utility. Imaging replaces the contents of the USB device you select.
3. Boot the USB in UEFI mode. The tested VM had Secure Boot enabled and its firmware already trusted Ventoy. Choose the NAS installer entry.
4. In **Installation Destination**, select the intended OS disk and click **Done**. Select **Encrypt my data** here if you want LUKS2 for the OS disk. Set the keyboard and network as needed and create an administrator. The package source and software selection are supplied by the ISO. Click **Begin Installation** after verifying the destination.
5. Remove the installer when Anaconda finishes and boot the installed disk. Unlock LUKS if selected. Log in to the local console as the administrator to complete the Secure Boot setup.

The ISO includes all packages used by the installer, including Samba and NFS. Its defaults use US English, the US keyboard layout and the Europe/Berlin time zone. Pool creation is a separate operation after installation.

## Enroll the ZFS signing key

UEFI Secure Boot checks signatures on kernel modules. The NAS generates its own passphrase-protected signing key for the OpenZFS modules. The repository’s RPM signing key serves a different purpose and is never the machine’s module-signing key.

1. Check `mokutil --sb-state`. On an ISO install, the first interactive administrator login starts the enrollment workflow. On a DNF install, run `sudo almalinux-zfs-nas-enroll` in an interactive terminal. Have access to the machine’s console for the reboot.
2. Choose and save the **private signing-key passphrase**. The helper signs the modules and displays a separate **one-time enrollment code**.
3. Reboot. In MokManager choose **Enroll MOK → Continue → Yes**, enter the one-time code, and choose **Reboot**. Unlock the system disk if prompted.
4. Log in again. On a DNF installation you can rerun `sudo almalinux-zfs-nas-enroll` to confirm enrollment and finish the guided workflow. Verify the running system.

```bash
mokutil --sb-state
sudo mokutil --test-key /root/nas-module-signing/MOK.der
modinfo -F signer zfs
lsmod | grep '^zfs'
sudo zfs version
```

Before enrollment, the boot-time loader defers ZFS. After enrollment the expected module signer is `NAS OpenZFS module signing`. Keep the signing passphrase and a protected backup of the machine’s signing material for future module updates. On systems with Secure Boot disabled, the supplied vendor modules load directly.

**Encryption choices.** LUKS2 protects the OS disk when selected in Anaconda. Native ZFS encryption is configured per dataset when creating storage. A DNF install adds software to the existing system. AMD fTPM/TPM2 automatic unlock is a separate, machine-specific enrollment, and the RC1 ISO was tested using a LUKS passphrase. Keep a working disk recovery passphrase before changing the unlock policy.

## Connect to Cockpit and configure shares

Open `https://<nas-hostname-or-IP>:9090` from your management network and sign in with a local administrator account. The Cockpit socket starts the web service on demand. Check the initially presented TLS certificate through a trusted channel or configure your own certificate.

For a DNF install, inspect the active firewall zones before opening services. If firewalld is managing the NAS firewall, substitute the actual zone attached to your trusted LAN. Allow only the services you intend that network to reach.

```bash
sudo firewall-cmd --get-active-zones
# Example only, if the NAS management and client interface is in the internal zone
sudo firewall-cmd --permanent --zone=internal --add-service=cockpit
sudo firewall-cmd --permanent --zone=internal --add-service=samba
sudo firewall-cmd --permanent --zone=internal --add-service=nfs
sudo firewall-cmd --reload
```

The ISO configures firewall services during installation. Review the active zone there as well. If you use another firewall, apply the equivalent policy there. The readback test used NFSv4.2.

- **ZFS.** In the ZFS plugin, identify the intended data disks by model, serial and size before creating a pool. Create a dataset with a mountpoint for the share. Store a dataset encryption key or passphrase separately and test a backup and restore.
- **SMB.** In File Sharing, create a Samba share for the dataset mountpoint and set its allowed users and filesystem permissions. For standalone local users, create a Samba credential with `sudo smbpasswd -a USER`. Check the live configuration with `testparm -s` and `sudo net conf list`.
- **NFS.** Export the dataset to the intended client addresses or subnet. Inspect the active exports with `sudo exportfs -v`. The Cockpit configuration file is `/etc/exports.d/cockpit-file-sharing.exports`.
- **SELinux.** The installed NAS was tested in enforcing mode. Assign appropriate persistent file contexts for the actual share paths. Test access from a real client using its intended identity and permissions.

## Manage disk partitions in Cockpit

On a NAS installed from the r5 RC1 ISO, install the partition manager from the standard AlmaLinux AppStream repository:

```bash
sudo dnf install cockpit-storaged
```

A new DNF installation of `almalinux-zfs-nas` includes the partition manager. If you already installed the metapackage from GitHub, run `sudo dnf --refresh upgrade almalinux-zfs-nas` to pull it in.

Sign out of Cockpit and sign back in. Open **Storage** and switch to **Administrative access** if prompted. Select the target drive and check its device name, serial number and capacity. For a new disk, open the drive’s actions menu, choose **Create partition table**, select **GPT**, and click **Initialize**. In the **Free space** row, open the actions menu and choose **Create partition**. Set the size, filesystem, and mount point, then choose **Create and mount** or **Create only**. Formatting a disk or partition erases data on that device. Keep disks belonging to an existing ZFS pool out of these operations. Use **ZFS** to manage pools and datasets. [Partition management in the EL10 web console](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/managing_file_systems/managing-partitions-using-the-web-console)

## Updates and checks

Use `sudo dnf upgrade --refresh` to preview and apply updates from your enabled repositories. The GitHub DNF repository carries a curated set of versions. Review changes to the kernel and kmod together. The local Python binding requires OpenZFS 2.4.x. The ISO originally configures the OpenZFS 2.4 kmod channel, while a stock DNF installation gets the curated OpenZFS packages from this repository.

```bash
rpm -q almalinux-zfs-nas cockpit-zfs cockpit-file-sharing cockpit-alerts python3-libzfs zfs kmod-zfs
uname -r
systemctl is-active cockpit.socket smb.service nfs-server.service
sudo zpool status
sudo exportfs -v
sudo testparm -s
```

The ISO predates the `almalinux-zfs-nas` metapackage, so the first package in that query can be absent on an ISO-installed host. After a kernel change, check the default boot kernel while you still have a known-working boot entry.

```bash
next_kernel=$(basename "$(grubby --default-kernel)")
next_kernel=${next_kernel#vmlinuz-}
modinfo -k "$next_kernel" zfs
modinfo -k "$next_kernel" -F signer spl
modinfo -k "$next_kernel" -F signer zfs
```

A replacement `kmod-zfs` RPM installs fresh vendor module files. On Secure Boot systems, sign that installed build with the already enrolled machine key before rebooting. On the DNF installation run `sudo /usr/libexec/almalinux-zfs-nas/sign-nas-zfs`; it downloads and verifies the exact installed vendor RPM, or accepts the matching RPM as an argument. For the ISO’s original kit, run `sudo /root/NAS-Secure-Boot/sign-nas-zfs /path/to/matching-kmod-zfs.rpm`. Recheck both signer outputs. If the default kernel has no matching module, use the known-working kernel until a compatible kmod is available.

## Repository trust and package sources

The DNF configuration enables both `gpgcheck=1` and `repo_gpgcheck=1`. The project key signs repository metadata, the integration RPM and the locally built Python binding. Mirrored OpenZFS, EPEL and 45Drives RPMs retain the upstream signatures. The independent project repository is published from the `main` branch. [DNF configuration](repository/almalinux-zfs-nas.repo) · [Package versions, licenses and source RPM names](repository/packages.tsv) · [Package SHA-256 manifest](repository/package-sha256.txt)

| Key | Full fingerprint |
| --- | --- |
| Project | `A7E1 E914 669B CA33 508A AF6F 9762 E2BF 5E55 AF4F` |
| 45Drives | `3FBD 7E03 4E80 BAF6 3D5A A9BB 9889 DBBC 731C 472B` |
| OpenZFS | `7DC7 299D CF7C 7FD9 CD87 701B A599 FD5E 9DB8 4141` |
| EPEL 10 | `7D8D 15CB FC4E 6268 8591 FB26 33D9 8517 E37E D158` |

The RC1 ISO contains OpenZFS 2.4.5, Cockpit ZFS 1.4.1, File Sharing 4.6.4 and Alerts 4.0.27. The Cockpit plugins carry upstream EL9 `noarch` tags. The Python binding was built for EL10’s Python 3.12 from the 45Drives 2.4.2-2 source. The upstream packages retain their own licenses. [45Drives](https://github.com/45Drives) · [OpenZFS](https://github.com/openzfs/zfs) · [Fedora EPEL](https://docs.fedoraproject.org/en-US/epel/) · [AlmaLinux source packages](https://repo.almalinux.org/almalinux/10/)

The release also carries a project-signed checksum list. To verify it independently of DNF, download `SHA256SUMS`, `SHA256SUMS.asc`, and the image from the same release. Use a disposable keyring, compare the displayed fingerprint with the project fingerprint above, and then verify the signature and the downloaded files.

```bash
keyring=$(mktemp -d)
curl -fLSs https://raw.githubusercontent.com/schieberegister/almalinux-zfs-nas/main/repository/keys/project.asc -o "$keyring/project.asc"
gpg --homedir "$keyring" --show-keys --with-fingerprint "$keyring/project.asc"
gpg --homedir "$keyring" --import "$keyring/project.asc"
gpg --homedir "$keyring" --verify SHA256SUMS.asc SHA256SUMS
sha256sum --ignore-missing -c SHA256SUMS
```

The [updated integration source RPM](repository/SRPMS/almalinux-zfs-nas-5-0.1.rc1.1.el10.src.rpm) corresponds to the DNF build that adds Cockpit Storage. The [source archive](https://github.com/schieberegister/almalinux-zfs-nas/releases/download/r5-rc1/almalinux-zfs-nas-r5-rc1-dnf-sources.tar) includes the project and Python-binding source RPMs and the listed upstream source packages. Its `CONTENTS.md` records coverage. The Alerts 4.0.27-4 source RPM was unavailable from the checked upstream endpoints when the archive was built. The [full ISO inventory](installer/package-manifest.tsv) maps each of the 800 installer RPMs to its source RPM.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Installer asks for a mirror, software selection, or reports missing Samba or kernel packages | Check the ISO checksum and RC1 filename. Boot the NAS installer entry and keep the media connected. The summary should show a disk-confirmation prompt. Anaconda records its source in `/tmp/nas-source.log` and package decisions in `/tmp/packaging.log`. |
| DNF cannot see the metapackage | Check `dnf repolist --enabled`, OS major version, architecture and HTTPS access to `raw.githubusercontent.com`. Run `sudo dnf --refresh info almalinux-zfs-nas`. An unsupported architecture has no repository tree. |
| DNF rejects a signature | Check the URL, the fingerprints above and the system clock. Refresh metadata and verify the release checksums. Keep signature checking enabled. |
| ZFS missing or “Key was rejected by service” | Check `mokutil --sb-state`, the enrolled certificate, `modinfo -k "$(uname -r)" zfs`, and `journalctl -b -u nas-zfs-load.service`. Complete enrollment or sign the replacement kmod as appropriate. |
| Cockpit works but a share is inaccessible | Check the service, active firewall zone, Samba user or NFS export restrictions, filesystem permissions and SELinux AVCs. Test with the same account and client network that will actually use the share. |
| “CPU does not support x86-64-v3” | Use a CPU or emulator exposing the v3 instruction set. The x86 emulator in Parallels Desktop 27.1 on the tested M2 Max lacked required CPU features. QEMU x86_64 software emulation with `-cpu max` ran the installer. |

For a support report, include the OS release, architecture, running kernel, installed ZFS package versions, Secure Boot state and the relevant log excerpt. Remove private keys, passwords, one-time codes, dataset keys and identifying network details before sharing logs.

## Project files and verification

- [Installer inputs](installer/) include the RC1 Kickstart, UI configuration and first-login Secure Boot helpers.
- [RPM packaging](packaging/) and [installed runtime scripts](runtime/) define the online installation path.
- [Stock DNF verification](docs/stock-dnf-validation.md) covers the public repository, repeatable setup, two kernels, actual firmware enrollment, and encrypted SMB/NFS readbacks.
- [ISO verification](docs/rc1-iso-validation.md) covers the offline install, Secure Boot, encrypted storage and SMB/NFS readbacks.
- [Maintainer guide](docs/packaging.md) covers RPM builds, repository signing, metadata refresh and publishing.
- [GitHub Releases](https://github.com/schieberegister/almalinux-zfs-nas/releases) carry versioned images, checksums and packaging sources. The ISO is distributed as a release asset.
