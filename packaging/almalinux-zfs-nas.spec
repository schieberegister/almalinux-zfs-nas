Name:           almalinux-zfs-nas
Version:        5
Release:        0.1.rc1.1%{?dist}
Summary:        OpenZFS, 45Drives Cockpit plugins and file services for AlmaLinux 10
License:        0BSD
URL:            https://github.com/schieberegister/almalinux-zfs-nas
Source0:        almalinux-zfs-nas-runtime.tar.gz
ExclusiveArch:  x86_64
Requires:       almalinux-release >= 10, almalinux-release < 11
Requires:       kernel, kernel-modules, kernel-devel, kmod-zfs, zfs >= 2.4, zfs < 2.5
Requires:       cockpit, cockpit-storaged, cockpit-alerts, cockpit-file-sharing, cockpit-zfs, python3-libzfs
Requires:       samba, samba-client, nfs-utils, firewalld, policycoreutils-python-utils
Requires:       dnf-plugins-core, mokutil, openssl, grubby, cpio, dracut, util-linux

%description
Installs NAS services and the 45Drives management tools. Run
almalinux-zfs-nas-setup after installation to configure and start the services.

%prep
%setup -q -n runtime

%install
install -Dpm755 almalinux-zfs-nas-setup %{buildroot}%{_sbindir}/almalinux-zfs-nas-setup
install -Dpm755 almalinux-zfs-nas-enroll %{buildroot}%{_sbindir}/almalinux-zfs-nas-enroll
install -Dpm755 sign-nas-zfs %{buildroot}%{_libexecdir}/%{name}/sign-nas-zfs
install -Dpm755 nas-zfs-can-load %{buildroot}%{_libexecdir}/%{name}/nas-zfs-can-load
install -Dpm644 nas-zfs-load.service %{buildroot}/usr/lib/systemd/system/nas-zfs-load.service
install -Dpm644 openzfs.asc %{buildroot}%{_datadir}/%{name}/openzfs.asc

%post
%systemd_post nas-zfs-load.service

%preun
%systemd_preun nas-zfs-load.service

%postun
%systemd_postun nas-zfs-load.service

%files
%license LICENSE
%{_sbindir}/almalinux-zfs-nas-*
%{_libexecdir}/%{name}/
%{_datadir}/%{name}/
/usr/lib/systemd/system/nas-zfs-load.service
