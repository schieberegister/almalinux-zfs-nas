# AlmaLinux Atomic ZFS NAS

The NAS is built from the headless AlmaLinux 10 bootc image for x86-64-v3. The OS kernel, OpenZFS 2.4.5, Cockpit Storage, the 45Drives ZFS, File Sharing and Alerts plugins, Samba and NFS are part of the same deployment. AlmaLinux currently labels its bootc base experimental. [AlmaLinux bootc images](https://github.com/AlmaLinux/bootc-images)

## Install the atomic ISO

Download the ISO, checksum and checksum signature from the same release. The project's OpenPGP signing key has fingerprint `A7E1 E914 669B CA33 508A AF6F 9762 E2BF 5E55 AF4F`. Compare that fingerprint with the one printed by the first command, then verify both the signature and the downloaded bytes. On macOS, use `shasum -a 256 -c` for the last command. [Atomic release downloads](https://github.com/schieberegister/almalinux-zfs-nas/releases/tag/atomic-v1-rc4) · [Project public key](../repository/keys/project.asc)

```bash
gpg --show-keys --with-fingerprint project.asc
gpg --import project.asc
iso=AlmaLinux-10.3-Atomic-ZFS-NAS-x86_64.iso
gpg --verify "$iso.sha256.asc" "$iso.sha256"
sha256sum -c "$iso.sha256"
```

**For automatic TPM2 unlock on a new RC4 installation**

1. Enable UEFI Secure Boot and TPM 2.0 in firmware before starting the installer. Write the verified ISO to USB or attach it to a VM. The ISO contains the NAS image and works offline.
2. Select the dedicated OS disk, automatic partitioning and **Encrypt my data**. Set a strong recovery passphrase and keep a protected offline copy. Set the keyboard and network as needed and create an administrator.
3. Keep the media connected until the firmware restarts. Boot the installed OS disk directly. The installer uses a separate random key for automatic unlock. Keep the machine and media trusted through setup. The temporary TPM policy covers firmware and Secure Boot until the installed system binds to its boot files. See [first-boot security and manual mode](../docs/tpm-unlock.md#automatic-enrollment-on-rc4).
4. [Enroll the project certificate](#shared-secure-boot-certificate) if needed. After approval and reboot, run `sudo nas-tpm check`. The new system disk needs no manual enrollment on a supported installation. [Additional data disks](../docs/tpm-unlock.md#new-zfs-data-disks) have their own enrollment step.

Use `sudo bootc status` to see the running image and update source. On first boot it shows the embedded manifest digest. The first registry update stages the published manifest for the same filesystem content. [VM verification results](../docs/atomic-validation.md)

If the installer ran offline, connect the intended network adapter in Cockpit or at the local console before using remote services. Run `nmcli connection show` and `nmcli device status` to identify the profile and interface. For a DHCP profile that should start on every boot, run `sudo nmcli connection modify "<profile>" connection.autoconnect yes`, then `sudo nmcli connection up "<profile>"`.

## Shared Secure Boot certificate

All atomic NAS machines use the same project certificate. The image contains the certificate and the signed `spl` and `zfs` modules. The private key belongs to the publisher. A conventional r5 RC1 machine with its old machine-specific key must enroll the project certificate once to boot the project's signed ZFS modules.

The module certificate has subject `CN=AlmaLinux ZFS NAS project module signing` and SHA-256 fingerprint:

```text
6F:E6:60:75:02:36:8F:79:1C:F1:19:CF:7E:20:D5:24:1F:2B:87:D0:CF:C3:C1:33:3B:87:D4:74:15:27:09:1D
```

On an installed atomic NAS with Secure Boot enabled and access to its physical or remote firmware console:

1. Run `sudo almalinux-zfs-nas-enroll`. Compare the displayed fingerprint with the one above. Choose a temporary enrollment password.
2. Run `sudo systemctl reboot`. In MokManager, select **Enroll MOK → Continue → Yes**, enter that temporary password, and reboot.
3. Check enrollment and both modules. This enrollment also applies to future project-signed module versions.

```bash
mokutil --sb-state
sudo mokutil --test-key /usr/share/almalinux-zfs-nas/nas-module.der
modinfo -F signer spl
modinfo -F signer zfs
sudo zfs version
```

You can also enroll the [same public DER certificate](modules/nas-module.der) from conventional r5 RC1 before a disk migration. Check its SHA-256 fingerprint with `openssl x509 -in nas-module.der -inform DER -noout -fingerprint -sha256`, run `sudo mokutil --import nas-module.der`, and complete the same MokManager steps. Leave the old owner certificate enrolled while retaining the r5 RC1 disk as a fallback.

Firmware resets or replacement motherboards can require enrollment again. System disk encryption and native ZFS dataset keys remain separate from this public certificate.

## Moving an existing NAS

The r5 RC1 ISO installed conventional AlmaLinux. Adding the DNF repository or importing a MOK alone does not migrate that installation to bootc. Use a separate OS disk for the atomic installation. Back up the NAS configuration, share identities, pool and dataset details, encryption keys and recovery passphrases first. Disconnect pool drives while installing the OS. Keep the original boot disk for recovery.

After signing in and completing enrollment, reconnect the data disks and inspect `sudo zpool import`. Import the intended pools, supply their existing dataset keys, restore share configuration and permissions, then test access from a client. Keep pool feature flags compatible with the original NAS throughout the migration. OS rollback switches deployments. Changes to pool data, ZFS feature flags, and persistent application state have their own recovery requirements.

## Encrypted installations and TPM2

On an existing RC3 installation or a manual setup, finish certificate enrollment and run the commands below. The helper uses the recovery passphrase once per new LUKS2 volume. It covers the encrypted system and imported LUKS-backed pools. An image upgrade alone leaves existing keys unchanged.

```bash
sudo nas-tpm enroll
sudo nas-tpm check
```

For new data drives, follow the [LUKS2 pool and recovery guide](../docs/tpm-unlock.md#new-zfs-data-disks). A disk containing a plaintext pool needs separate migration. Keep console access and recovery passphrases ready for boot changes. The shared certificate signs kernel modules. The TPM unlock keys are local to each NAS.

## Creating a pool on the atomic NAS

**For encrypted disks, use [the LUKS2 pool procedure](../docs/tpm-unlock.md#new-zfs-data-disks).** The standard wizard below can use raw disks directly and does not add LUKS encryption.

With administrative access in Cockpit, open **45Drives ZFS → Pools → Create Storage Pool**. The wizard shows the mountpoint on the review screen. A pool named `tank` mounts at `/var/srv/zfs/tank`. A child dataset named `media` inherits `/var/srv/zfs/tank/media`. Use the dataset's mounted path for a file share. Its contents live on the ZFS disks. The atomic OS root stays read-only.

On atomic RC1, use `sudo bootc upgrade` and reboot to get the updated wizard. Sign back into Cockpit after reboot. The update applies the default to new pools. Existing pools retain their saved mountpoints.

For command-line creation, pass `-m /var/srv/zfs/tank` to `zpool create` before the pool name. The OpenZFS command-line default is still `/tank`. [OpenZFS pool creation options](https://openzfs.github.io/openzfs-docs/man/master/8/zpool-create.8.html)

### Recover a pool after a read-only mount error

Pool creation can finish on disk before the mount fails. Check the existing pool **before retrying the wizard or reusing its disks**. Substitute your actual pool name for `tank`.

```bash
sudo zpool list
sudo zpool status tank
sudo zfs get -r mountpoint,mounted,canmount tank
```

For a newly created, online pool with the default `/tank` mountpoint, `mounted=no`, `canmount=on`, and no active child filesystems, set a persistent mountpoint at an unused path. This also works immediately on atomic RC1.

```bash
sudo mkdir -p /var/srv/zfs
sudo zfs set mountpoint=/var/srv/zfs/tank tank
sudo zfs list -r -o name,mountpoint,mounted tank
```

Confirm `mounted=yes` before writing or sharing files. If the wizard stopped before creating the first child dataset, create it from **Datasets**. If the pool is absent from `zpool list`, inspect `sudo zpool import` for available pools before using those disks. Changing an existing pool's mountpoint can move inherited mountpoints, so check existing dataset paths and shares first.

## Operating the atomic NAS

Use Cockpit on HTTPS port 9090. **Storage** manages disks and partitions. **45Drives ZFS** manages pools and datasets. **File Sharing** manages SMB and NFS. Verify the trusted firewall zone before exposing these services. The [NAS administration guide](../README.md#connect-to-cockpit-and-configure-shares) includes firewall and share configuration examples.

### Sharing a dataset with Samba

On an SELinux-enforcing NAS, the mounted pool root can have type `unlabeled_t`. Samba needs permission to traverse that directory as well as read the shared dataset. For a new share at `tank/media`, confirm the two mounted paths with `sudo zfs list -o name,mountpoint,mounted -r tank`. Restore the parent directory's default label and give just the intended share a persistent Samba label.

```bash
sudo restorecon -v /var/srv/zfs/tank
sudo semanage fcontext -a -t samba_share_t '/var/srv/zfs/tank/media(/.*)?'
sudo restorecon -Rxv /var/srv/zfs/tank/media
```

The example assumes a new file-context rule. Adapt the path to your dataset and escape regular expression characters in the rule. In Cockpit File Sharing, use `/var/srv/zfs/tank/media` as the share path and set the intended users and permissions.

### Sharing a dataset with NFSv4

Give clients an explicit NFSv4 root on the data filesystem. This example uses a pool root dedicated to exports and a child dataset named `media`. Only use a parent whose contents may be visible to these clients. Replace the example subnet with your client subnet and choose permissions appropriate for each share.

```exports
/var/srv/zfs/tank         192.0.2.0/24(ro,sync,root_squash,no_subtree_check,fsid=0)
/var/srv/zfs/tank/media   192.0.2.0/24(ro,sync,root_squash,no_subtree_check,fsid=10)
```

Set these exports in Cockpit File Sharing or in `/etc/exports.d/nas.exports`, run `sudo exportfs -ra`, and mount `NAS:/media` on the client. The client path is relative to the `fsid=0` export. Assign distinct export IDs to the child datasets.

### Updates and rollback

`bootc status` shows the booted, staged and rollback deployments. For TPM-bound disks, arrange console access and have the [recovery passphrases](../docs/tpm-unlock.md#boot-and-recovery) available before staging an upgrade or rollback. On machines tracking the published registry channel, `sudo bootc upgrade` stages the next release. Reboot to activate it. To select the previous available deployment, run `sudo bootc rollback`, then reboot. Keep NAS configuration under `/etc` and application state under `/var`. Add system packages to the image recipe and rebuild when the NAS software set changes.

## How signing works

The module-signing certificate has the shim module-only extended key usage. Its [public DER file](modules/nas-module.der) can be inspected with `openssl x509 -in nas-module.der -inform DER -noout -subject -fingerprint -sha256`.

The maintainer verifies the vendor-signed kmod RPM, then produces detached CMS signatures for its exact `spl.ko` and `zfs.ko` bytes. A trusted Linux signer can run `atomic/sign-modules /path/to/kmod-zfs.rpm /path/to/encrypted-module-signing.key` from the checkout. The build checks both SHA-256 digests, verifies each CMS signature with the pinned public certificate, attaches it using the kernel signing tool, and checks the effective kernel module signer. A changed kmod requires maintainer approval and new signatures before it can build.

Keep a protected recovery copy of the publisher’s encrypted module-signing key and a separately protected way to unlock it. The current certificate expires on December 24, 2036. For a planned rotation, enroll the replacement public certificate on the fleet before rolling out modules signed with the replacement key.

The DNF repository and container release signature use the existing project OpenPGP key. The firmware and Linux kernel use the shared module certificate. [Containerfile](Containerfile) · [RPM package trust](../README.md#repository-trust-and-package-sources)

## Publishing an update

1. Update the pinned AlmaLinux base and the RPM snapshot in a review branch. For new module bytes, use `atomic/sign-modules` on the signing machine and commit the two detached signatures and their hashes. The GitHub builds use only public material.
2. Run the **Build atomic NAS candidate** workflow. Test the resulting commit-specific image by its SHA-256 manifest digest on a disposable NAS. The first release's verification record covers enrollment, encrypted ZFS, SMB, NFS, updates and rollback.
3. Approve the tested manifest on the signing machine with `atomic/sign-image sha256:<digest>`. Publish the resulting signature under `atomic/signatures` on `main` so clients can verify it. Set the approved digest and the next release tag in `atomic/release.json`.
4. Run **Build atomic installation ISO** with that revision. Download its artifact and install it offline on a fresh VM. Record the successful build run ID in `atomic/release.json`. Update `installer/latest.json`, the matching checksum and OpenPGP signature in `atomic/`, and the release notes.
5. Push the matching `atomic-v*` tag on the reviewed release commit. **Publish signed atomic channel** checks the manifest signature, updates the release and `:atomic` registry tags, verifies the installer checksum and uploads the assets to a draft GitHub release. Review its asset sizes and digests before publishing the draft.
