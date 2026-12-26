# Building and publishing the RPM repository

Build on AlmaLinux 10 x86_64. The DNF repository is the directory `repository/el10/x86_64` in this Git checkout. GitHub serves its signed `repodata/repomd.xml` and small RPMs over HTTPS. ISO images and source archives are GitHub Release assets.

## Integration package

Install `rpm-build`, `systemd-rpm-macros`, `rpm-sign`, `gnupg2`, and `createrepo_c` on a build system. Run the following in a checkout.

```bash
top=$(mktemp -d)
packaging/build-rpm "$top"
rpm -qpl "$top"/RPMS/x86_64/almalinux-zfs-nas-*.rpm
rpm -qp --requires "$top"/RPMS/x86_64/almalinux-zfs-nas-*.rpm
```

The build produces a binary and a matching source RPM. The setup and enrollment scripts are in `runtime/`; the spec declares the services and storage tools to install. The unchanged historical installer versions of the helpers are under `installer/secure-boot/`.

## Python binding

The EL10 binding was built from the 45Drives v2.4.2-2 source archive using the checked-in spec, Python 3.12, Cython 3.0.12 and the OpenZFS 2.4 development headers. Its upstream source is included in the published project source RPM. The original source archive SHA-256 is `d1cf05dcbea459f5fc1a2ff080b9314b3b56eb2d0a6ecf1b9fe3c8b241287d2e`.

Install the spec’s build requirements on the builder, including `libzfs7-devel` from the OpenZFS 2.4 repository. Use a private build environment and the matching CPython 3.12 x86_64 Cython 3.0.12 wheel. The RC1 build used the manylinux2014 wheel with SHA-256 `0faa5e39e5c8cdf6f9c3b1c3f24972826e45911e7f5b99cf99453fca5432f45e`. With the extracted source RPM’s tarball and spec staged in the RPM build tree:

```bash
python3 -m pip install --no-index --no-deps --target="$top/build-python" ./Cython-3.0.12-cp312-*.whl
PYTHONPATH="$top/build-python" rpmbuild --define "_topdir $top" -ba packaging/python3-libzfs.spec
```

[Upstream binding](https://github.com/45Drives/python3-libzfs) · [OpenZFS EL packaging](https://openzfs.github.io/openzfs-docs/Getting%20Started/RHEL-based%20distro/index.html)

## Repository update

1. Obtain vendor binaries and their corresponding sources. Verify the vendor signatures with the public keys in `repository/keys`. Review the compatibility of the kmod, the userspace libraries and the Python binding before updating the snapshot.
2. Sign project-built RPMs with the project’s private GPG key using `rpmsign --define "_gpg_name $fingerprint" --addsign file.rpm`. Keep the signing environment and backups outside this checkout. Leave upstream signatures in place.
3. Put the reviewed binaries in `repository/el10/x86_64/Packages/`. Run `packaging/update-repodata "$fingerprint"`. It verifies RPM signatures in an isolated keyring, generates metadata, signs the metadata, and refreshes the package inventory. Keep previous files needed by clients with cached metadata during transitions.
4. Commit packages, metadata, signature and manifests together. Test the public URL on a clean stock AlmaLinux system with signature checks enabled. Check both the running kernel and the next boot kernel, Cockpit, the Python binding, authenticated SMB and an NFS read.
5. For a new ISO, create a draft release, upload the ISO and matching checksum, verify GitHub’s recorded asset digest and byte count, then publish. Use the prerelease flag for a release candidate and update `installer/latest.json` and the versioned download link in the README.

The public installer directory records the configuration embedded in RC1. The released ISO and its checksum identify the exact tested bytes. RPM package rebuilds and ISO remasters can produce different bytes.
