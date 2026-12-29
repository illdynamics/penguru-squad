#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(tr -d '[:space:]' < VERSION)
kind=${1:?deb, rpm or nuxel}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
root="$work/root"
mkdir -p "$root" dist
name=penguru-squad
arch=x86_64
requires='python3 >= 3.10, xdg-utils'
case "$kind" in
  deb|rpm)
    python3 portable/build.py
    mkdir -p "$root/usr/share/penguru-squad" "$root/usr/share/icons/hicolor/192x192/apps"
    install -Dm644 portable/desktop.py "$root/usr/share/penguru-squad/desktop.py"
    install -Dm644 portable/models.py "$root/usr/share/penguru-squad/models.py"
    if [[ -f dist/native/libpenguru.so || ${GITHUB_ACTIONS:-} == true ]]; then
      install -Dm755 dist/native/libpenguru.so "$root/usr/share/penguru-squad/libpenguru.so"
      install -Dm644 dist/native/llama-LICENSE "$root/usr/share/licenses/$name/llama-LICENSE"
    fi
    install -Dm644 dist/portable.html "$root/usr/share/penguru-squad/portable.html"
    install -Dm644 pwa/nuxel-apps/penguru/icons/penguru-192.png "$root/usr/share/icons/hicolor/192x192/apps/penguru-squad.png"
    mkdir -p "$root/usr/bin" "$root/usr/share/applications"
    printf '%s\n' '#!/bin/sh' 'exec /usr/bin/python3 -I /usr/share/penguru-squad/desktop.py "$@"' > "$root/usr/bin/penguru-squad"
    chmod 755 "$root/usr/bin/penguru-squad"
    cat > "$root/usr/share/applications/penguru-squad.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=PenGuru Squad
Exec=penguru-squad
Icon=penguru-squad
Terminal=false
Categories=Utility;Development;
DESKTOP
    ;;
  nuxel)
    name=penguru-squad-nuxel
    arch=aarch64
    requires='python3 >= 3.11, systemd, python3-cryptography'
    dest="$root/usr/share/penguru-squad-nuxel"
    mkdir -p "$dest" "$root/usr/sbin"
    cp -a services pwa assets tools README.md VERSION "$dest/"
    find "$dest" -name __pycache__ -type d -prune -exec rm -rf {} +
    for f in dist/llama/penguru-llama-worker dist/speech/whisper-cli; do
      readelf -h "$f" | grep 'Machine:.*AArch64' >/dev/null
    done
    mkdir -p "$dest/runtime"
    cp -a dist/llama dist/speech "$dest/runtime/"
    install -Dm755 packaging/nuxel-apply.sh "$root/usr/sbin/penguru-nuxel-apply"
    ;;
  *) exit 2;;
esac
mkdir -p "$root/usr/share/licenses/$name"
install -Dm644 LICENSE "$root/usr/share/licenses/$name/LICENSE"
if [[ $kind == deb ]]; then
  mkdir -p "$root/DEBIAN"
  cat > "$root/DEBIAN/control" <<CONTROL
Package: penguru-squad
Version: ${version}
Architecture: amd64
Maintainer: PenGuru Squad <penguru@localhost.invalid>
Depends: python3 (>= 3.10), xdg-utils
Description: PenGuru Squad local desktop assistant
 Built-in offline replies and optional local llama-server generation.
CONTROL
  out=dist/penguru-squad_${version}_amd64.deb
  dpkg-deb --root-owner-group --build "$root" "$out"
  test "$(dpkg-deb -f "$out" Version)" = "$version"
  test "$(dpkg-deb -f "$out" Architecture)" = amd64
  dpkg-deb --info "$out"
  dpkg-deb --extract "$out" "$work/check"
  test -x "$work/check/usr/bin/penguru-squad"
  python3 -I "$work/check/usr/share/penguru-squad/desktop.py" --check
  exit
fi
test "$(uname -m)" = "$arch"
mkdir -p "$work"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
cat > "$work/package.spec" <<SPEC
%global debug_package %{nil}
%global __os_install_post %{nil}
Name: $name
Version: ${version}
Release: 1
Summary: PenGuru Squad local assistant ($kind)
License: MIT
BuildArch: $arch
Requires: $requires
AutoReqProv: no
%description
PenGuru Squad local assistant and platform integration.
%install
mkdir -p %{buildroot}
cp -a "$root"/. %{buildroot}/
%files
%defattr(-,root,root,-)
SPEC
if [[ $kind == nuxel ]]; then
  printf '%s\n' /usr/share/penguru-squad-nuxel /usr/sbin/penguru-nuxel-apply >> "$work/package.spec"
else
  printf '%s\n' /usr/bin/penguru-squad /usr/share/penguru-squad /usr/share/applications/penguru-squad.desktop /usr/share/icons/hicolor/192x192/apps/penguru-squad.png >> "$work/package.spec"
fi
echo "/usr/share/licenses/$name" >> "$work/package.spec"
rpmbuild --define "_topdir $work" -bb "$work/package.spec"
pkg=$(find "$work/RPMS" -name '*.rpm' -print -quit)
rpm -qpl "$pkg"
rpm -K --nosignature "$pkg"
cp "$pkg" dist/
test "$(rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}' "$pkg")" = "$name-$version-1.$arch"
mkdir "$work/extracted"
(cd "$work/extracted" && rpm2cpio "$pkg" | cpio -idm --quiet)
if [[ $kind == rpm ]]; then
  python3 -I "$work/extracted/usr/share/penguru-squad/desktop.py" --check
else
  runtime="$work/extracted/usr/share/penguru-squad-nuxel/runtime"
  (cd "$runtime/llama" && sha256sum -c SHA256SUMS)
  "$runtime/speech/whisper-cli" --help
  test -x "$work/extracted/usr/sbin/penguru-nuxel-apply"
fi
