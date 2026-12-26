%global debug_package %{nil}

Name:           python3-libzfs
Version:        2.4.2
Release:        2.lab1%{?dist}
Summary:        45Drives Python bindings for OpenZFS
License:        BSD-2-Clause
URL:            https://github.com/45Drives/python3-libzfs
Source0:        python3-libzfs-2.4.2-2.tar.gz
BuildRequires:  gcc, make, python3-devel, python3-setuptools, libzfs7-devel >= 2.4, libzfs7-devel < 2.5
Requires:       python(abi) = %{python3_version}
Requires:       zfs >= 2.4, zfs < 2.5

%description
Python bindings built from the 45Drives v2.4.2-2 release for the local AlmaLinux test VM.

%prep
%setup -q -n 45Drives-python3-libzfs-1563b8c

%build
./configure --prefix=/usr
CFLAGS="-O1 -g0" %{python3} setup.py build_ext --inplace

%install
install -d %{buildroot}%{python3_sitearch}
install -m 755 libzfs*.so %{buildroot}%{python3_sitearch}/

%files
%license LICENSE
%{python3_sitearch}/libzfs*.so
