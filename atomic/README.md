# AlmaLinux Atomic ZFS NAS

The NAS is built from the headless AlmaLinux 10 bootc image for x86-64-v3. The OS kernel, OpenZFS 2.4.5, Cockpit Storage, the 45Drives ZFS, File Sharing and Alerts plugins, Samba and NFS are part of the same deployment. AlmaLinux currently labels its bootc base experimental. [AlmaLinux bootc images](https://github.com/AlmaLinux/bootc-images)

## Shared Secure Boot certificate

All atomic NAS machines use the same project certificate. The image contains the certificate and the signed `spl` and `zfs` modules. The private key belongs to the publisher. An existing RC1 machine with its old machine-specific key must enroll the project certificate once to boot the project's signed ZFS modules.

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

You can also enroll the [same public DER certificate](modules/nas-module.der) from RC1 before a disk migration. Check its SHA-256 fingerprint with `openssl x509 -in nas-module.der -inform DER -noout -fingerprint -sha256`, run `sudo mokutil --import nas-module.der`, and complete the same MokManager steps. Leave the old owner certificate enrolled while retaining the RC1 disk as a fallback.

Firmware resets or replacement motherboards can require enrollment again. System disk encryption and native ZFS dataset keys remain separate from this public certificate.

## Moving an existing NAS

The RC1 ISO installed conventional AlmaLinux. Adding the DNF repository or importing a MOK alone does not migrate that installation to bootc. Use a separate OS disk for the atomic installation. Back up the NAS configuration, share identities, pool and dataset details, encryption keys and recovery passphrases first. Disconnect pool drives while installing the OS. Keep the original boot disk for recovery.

After signing in and completing enrollment, reconnect the data disks and inspect `sudo zpool import`. Import the intended pools, supply their existing dataset keys, restore share configuration and permissions, then test access from a client. Keep pool feature flags compatible with the original NAS throughout the migration. OS rollback switches deployments. Changes to pool data, ZFS feature flags, and persistent application state have their own recovery requirements.

## Operating the atomic NAS

Use Cockpit on HTTPS port 9090. **Storage** manages disks and partitions. **45Drives ZFS** manages pools and datasets. **File Sharing** manages SMB and NFS. Verify the trusted firewall zone before exposing these services. The [NAS administration guide](../README.md#connect-to-cockpit-and-configure-shares) includes firewall and share configuration examples.

`bootc status` shows the booted, staged and rollback deployments. On machines tracking the published registry channel, `sudo bootc upgrade` stages the next release. Reboot to activate it. To select the previous available deployment, run `sudo bootc rollback`, then reboot. Keep NAS configuration under `/etc` and application state under `/var`. Add system packages to the image recipe and rebuild when the NAS software set changes.

## How signing works

The module-signing certificate has the shim module-only extended key usage. Its [public DER file](modules/nas-module.der) can be inspected with `openssl x509 -in nas-module.der -inform DER -noout -subject -fingerprint -sha256`.

The maintainer verifies the vendor-signed kmod RPM, then produces detached CMS signatures for its exact `spl.ko` and `zfs.ko` bytes. A trusted Linux signer can run `atomic/sign-modules /path/to/kmod-zfs.rpm /path/to/encrypted-module-signing.key` from the checkout. The build checks both SHA-256 digests, verifies each CMS signature with the pinned public certificate, attaches it using the kernel signing tool, and checks the effective kernel module signer. A changed kmod requires maintainer approval and new signatures before it can build.

The DNF repository and container release signature use the existing project OpenPGP key. The firmware and Linux kernel use the shared module certificate. [Containerfile](Containerfile) · [RPM package trust](../README.md#repository-trust-and-package-sources)
