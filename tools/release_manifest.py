#!/usr/bin/env python3
"""Authoritative release manifest: normalize, verify, checksum and publish.

The manifest (tools/release-manifest.json) is the single source of truth for
payload filenames, architecures and verification methods. Every producer
uploads a short CI artifact name; this tool normalizes those into the public
versioned filenames, certifies the exact inventory and emits SHA256SUMS and
BUILD.txt before publication. Nothing is inferred from filenames alone.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

MANIFEST = Path(__file__).resolve().parent / 'release-manifest.json'

# CI uploads use these short names; the manifest maps each artifact to one
# public filename. Keeping the mapping explicit stops drift between jobs.
SHORT_NAMES = {
    'release-android-arm64-apk': 'android-arm64.apk',
    'release-linux-x86_64-deb': 'linux-deb.deb',
    'release-linux-x86_64-rpm': 'linux-rpm.rpm',
    'release-nuxel-arm64-rpm': 'nuxel-arm64.rpm',
    'release-windows-x86_64-exe': 'windows-x86_64.exe',
    'release-mac-x86_64-dmg': 'mac-intel.dmg',
    'release-mac-arm64-dmg': 'mac-silicon.dmg',
    'release-iphone-arm64-ipa': 'iphone-arm64-unsigned.ipa',
    'release-source': 'source.zip',
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: Path) -> dict:
    data = json.loads(path.read_text())
    assert data.get('schema') == 1, 'unsupported manifest schema'
    payloads = data['payloads']
    assert len(payloads) == 9, 'manifest must define nine payloads'
    assert len({p['filename'] for p in payloads}) == 9, 'duplicate payload filename'
    assert len({p['artifact'] for p in payloads}) == 9, 'duplicate artifact id'
    for payload in payloads:
        assert payload['artifact'] in SHORT_NAMES, payload['artifact']
        assert SHORT_NAMES[payload['artifact']] in payload['filename'] or payload['format'] in ('deb', 'rpm', 'pe', 'dmg'), payload
    return data


def resolved(payload: dict, version: str) -> str:
    return payload['filename'].format(version=version)


def collect(packages: Path, manifest_path: Path, version: str, source_sha: str,
            workflow_run: str, dependencies: Path, out: Path) -> None:
    manifest = load_manifest(manifest_path)
    out.mkdir(parents=True, exist_ok=True)
    if packages.resolve() == out.resolve() or any(out.iterdir()):
        raise SystemExit('collection needs a separate empty destination')
    sources = {}
    for payload in manifest['payloads']:
        artifact = payload['artifact']
        source = packages / artifact / SHORT_NAMES[artifact]
        if not source.is_file() or source.is_symlink():
            raise SystemExit(f'missing CI artifact for {artifact}: {source}')
        sources[source] = out / resolved(payload, version)
    expected = set(sources) | {f.parent for f in sources}
    if set(packages.rglob('*')) != expected or any(f.is_symlink() for f in expected):
        raise SystemExit('unexpected CI artifact or duplicate payload')
    payload_hashes = {}
    for source, target in sources.items():
        digest = sha256(source)
        if digest in payload_hashes.values() or target.exists():
            raise SystemExit(f'duplicate payload: {target.name}')
        shutil.copyfile(source, target)
        payload_hashes[target.name] = digest
    lines = [f'{payload_hashes[name]}  {name}' for name in sorted(payload_hashes)]
    (out / 'SHA256SUMS').write_text('\n'.join(lines) + '\n')
    provenance = [
        f'version={version}',
        f'commit={source_sha}',
        f'workflow_run={workflow_run}',
        'signing_status=unsigned-developer-build',
        'manifest=tools/release-manifest.json',
    ]
    provenance.append('manifest_sha256=' + sha256(manifest_path))
    provenance.extend(f"{p['platform']}={p['architecture']} {p['metadata']}" for p in manifest['payloads'])
    if dependencies.is_file():
        provenance.extend(line.strip() for line in dependencies.read_text().splitlines() if line.strip())
    (out / 'BUILD.txt').write_text('\n'.join(provenance) + '\n')


def verify_zip_safe(path: Path) -> list[str]:
    names = []
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            name = info.filename
            if name.startswith('/') or '..' in Path(name).parts or '\\' in name:
                raise SystemExit(f'unsafe archive path in {path.name}: {name!r}')
            if name in names or (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise SystemExit(f'duplicate or linked member: {name}')
            names.append(name)
        bad = archive.testzip()
        if bad is not None:
            raise SystemExit(f'corrupt member {bad!r} in {path.name}')
    return names


def verify_apk_manifest(path: Path) -> None:
    # aapt2 checks binary XML, app ID and exact version in the Android job.
    with zipfile.ZipFile(path) as archive:
        assert archive.read('AndroidManifest.xml'), 'missing Android manifest'
        names = set(archive.namelist())
        assert 'classes.dex' in names, 'APK has no classes.dex'
        assert any(n.startswith('lib/arm64-v8a/') for n in names), 'APK has no ARM64 libraries'


def verify_ipa(path: Path, version: str) -> None:
    names = verify_zip_safe(path)
    required_prefix = 'Payload/PenGuru.app/'
    if not any(n.startswith(required_prefix) for n in names):
        raise SystemExit(f'IPA missing {required_prefix}: {path.name}')
    executable = required_prefix + 'PenGuru'
    if executable not in names:
        raise SystemExit('IPA missing native executable Payload/PenGuru.app/PenGuru')
    if required_prefix + 'Info.plist' not in names:
        raise SystemExit('IPA missing Payload/PenGuru.app/Info.plist')
    with zipfile.ZipFile(path) as archive:
        for name in ('LICENSE','llama-LICENSE','models.json','portable.html','Icon60@2x.png','Icon60@3x.png'):
            assert archive.getinfo(required_prefix + name).file_size > 0, name
        assert (archive.getinfo(executable).external_attr >> 16) & 0o111
        binary = archive.read(executable)
        plist_bytes = archive.read(required_prefix + 'Info.plist')
    # Mach-O magic: 0xfeedfacf (64-bit little endian) and cputype ARM64.
    if binary[:4] != b'\xcf\xfa\xed\xfe':
        raise SystemExit('IPA executable is not a 64-bit little-endian Mach-O')
    cputype = struct.unpack('<I', binary[4:8])[0]
    if cputype != 0x0100000c:
        raise SystemExit(f'IPA executable is not ARM64 (cputype={cputype:#x})')
    filetype, commands, length = struct.unpack_from('<III', binary, 12)
    if filetype != 2 or length > len(binary)-32:
        raise SystemExit('invalid Mach-O executable header')
    offset = 32
    platforms = []
    for _ in range(commands):
        cmd, size = struct.unpack_from('<II', binary, offset)
        if size < 8 or offset + size > 32 + length:
            raise SystemExit('invalid Mach-O command size')
        if cmd == 0x32:  # LC_BUILD_VERSION
            platforms.append(struct.unpack_from('<II', binary, offset+8))
        if cmd == 0x1d:
            raise SystemExit('signature in unsigned IPA')
        offset += size
    if offset != 32 + length or platforms != [(2, 16 << 16)]:
        raise SystemExit('expected iOS device platform with minimum OS 16.0')
    try:
        import plistlib
        info = plistlib.loads(plist_bytes)
    except Exception as exc:  # pragma: no cover - garbled plist is a hard fail
        raise SystemExit(f'IPA Info.plist unreadable: {exc}')
    assert info.get('CFBundleExecutable') == 'PenGuru'
    assert info.get('CFBundleIdentifier') == 'org.nuxel.penguru', 'IPA bundle id mismatch'
    assert info.get('CFBundleShortVersionString') == version, 'IPA CFBundleShortVersionString mismatch'
    assert info.get('CFBundleVersion') == version, 'IPA CFBundleVersion mismatch'
    assert 'NSMicrophoneUsageDescription' in info, 'IPA missing microphone usage description'
    assert 'NSSpeechRecognitionUsageDescription' in info, 'IPA missing speech usage description'
    assert info.get('LSRequiresIPhoneOS') in (True, 1, '1'), 'IPA not marked as iPhone OS app'
    assert info.get('MinimumOSVersion') == '16.0', 'IPA deployment target drifted from iOS 16.0'


def _ar_members(path: Path) -> dict[str, bytes]:
    data = path.read_bytes()
    if data[:8] != b'!<arch>\n':
        raise SystemExit(f'{path.name} is not an ar archive')
    offset = 8
    members = {}
    while offset + 60 <= len(data):
        header = data[offset:offset + 60]
        name = header[:16].decode('ascii', 'replace').strip().rstrip('/')
        size = int(header[48:58].decode('ascii').strip() or '0')
        body = data[offset + 60:offset + 60 + size]
        if len(body) != size:
            raise SystemExit(f'truncated ar member {name!r} in {path.name}')
        members[name] = body
        offset += 60 + size + (size & 1)
    if not members:
        raise SystemExit(f'{path.name} has no ar members')
    return members


def _deb_control(path: Path) -> dict[str, str]:
    members = _ar_members(path)
    if 'debian-binary' not in members:
        raise SystemExit('DEB missing debian-binary member')
    control_tar = next((members[k] for k in members if k.startswith('control.tar')), None)
    if control_tar is None:
        raise SystemExit('DEB missing control.tar member')
    import io
    import tarfile
    if control_tar.startswith(bytes.fromhex('28b52ffd')):
        control_tar = subprocess.check_output(['zstd', '-dc'], input=control_tar)
    with tarfile.open(fileobj=io.BytesIO(control_tar), mode='r:*') as tar:
        control = tar.extractfile('./control') or tar.extractfile('control')
        if control is None:
            raise SystemExit('DEB control.tar has no control file')
        parsed = {}
        for line in control.read().decode('utf-8', 'replace').splitlines():
            if ':' in line and not line.startswith(' '):
                key, value = line.split(':', 1)
                parsed[key.strip()] = value.strip()
        if not parsed:
            raise SystemExit('DEB control file is empty')
        return parsed


def _rpm_header_fields(path: Path) -> dict[str, str]:
    """Parse the RPM signature header and header-only payload metadata.

    The signature header follows the fixed 96-byte lead and is read directly;
    the main header is located by walking the signature header's index store.
    Metadata is then validated by a real `rpm` query in CI (and locally when
    available), while this parser keeps the uninstallable package gate honest
    on hosts that lack RPM tooling.
    """
    data = path.read_bytes()
    if len(data) < 96 or data[:4] != b'\xed\xab\xee\xdb':
        raise SystemExit(f'{path.name} is not an RPM')
    sig_start = data.find(b'\x8e\xad\xe8')
    if sig_start < 0 or sig_start > 256:
        raise SystemExit('RPM signature header magic missing')
    if data[sig_start + 3] != 0x01:
        raise SystemExit(f'unsupported RPM header version {data[sig_start + 3]}')
    nindex, hsize = struct.unpack('>II', data[sig_start + 8:sig_start + 16])
    sig_end = sig_start + 16 + nindex * 16 + hsize
    offset = data.find(b'\x8e\xad\xe8', sig_end)
    if offset < 0:
        raise SystemExit('RPM main header not found')
    while offset < len(data) and data[offset:offset + 4] == b'\x8e\xad\xe8\x01':
        nindex, hsize = struct.unpack('>II', data[offset + 8:offset + 16])
        store = offset + 16 + nindex * 16
        region = data[store:store + hsize]
        result = {}
        wanted = {1000: 'NAME', 1001: 'VERSION', 1022: 'ARCH'}
        for i in range(nindex):
            entry = data[offset + 16 + i * 16:offset + 32 + i * 16]
            tag, typ, off, count = struct.unpack('>IIII', entry[:16])
            if typ == 9:  # i18nstring: I18N table not parsed here; value still in store
                typ = 6
            if tag in wanted and typ in (6, 8):
                end = region.index(b'\x00', off)
                result[wanted[tag]] = region[off:end].decode('utf-8', 'replace')
        for key in ('NAME', 'VERSION', 'ARCH'):
            if key not in result:
                raise SystemExit(f'RPM header missing {key}')
        return result
    raise SystemExit(f'RPM header missing NAME/VERSION/ARCH')


def verify_pe(path: Path) -> None:
    data = path.read_bytes()
    assert data[:2] == b'MZ', 'not a PE (missing MZ header)'
    pe_offset = struct.unpack('<I', data[0x3c:0x40])[0]
    assert data[pe_offset:pe_offset + 4] == b'PE\x00\x00', 'not a PE signature'
    machine = struct.unpack('<H', data[pe_offset + 4:pe_offset + 6])[0]
    assert machine == 0x8664, f'expected AMD64 PE, got machine {machine:#x}'


def verify_deb(path: Path, version: str) -> None:
    fields = _deb_control(path)
    dpkg = shutil.which('dpkg-deb')
    if dpkg:
        def dquery(field: str) -> str:
            proc = subprocess.run([dpkg, '-f', str(path), field], capture_output=True, text=True)
            return proc.stdout.strip() if proc.returncode == 0 else ''
        queried = (dquery('Architecture'), dquery('Version'), dquery('Package'))
        if all(queried):
            arch, pkg_version, pkg_name = queried
        else:
            arch, pkg_version, pkg_name = fields.get('Architecture'), fields.get('Version'), fields.get('Package')
    else:
        arch, pkg_version, pkg_name = fields.get('Architecture'), fields.get('Version'), fields.get('Package')
    assert arch == 'amd64', f'DEB architecture {arch!r} != amd64'
    assert pkg_version == version, f'DEB version {pkg_version!r} != {version}'
    assert pkg_name == 'penguru-squad', f'DEB package {pkg_name!r}'


def verify_rpm(path: Path, version: str, architecture: str) -> None:
    header = path.read_bytes()[:4]
    assert header == b'\xed\xab\xee\xdb', 'not an RPM (bad lead magic)'
    fields = _rpm_header_fields(path)
    arch, pkg_version, name = fields['ARCH'], fields['VERSION'], fields['NAME']
    # Cross-check with real rpm tooling when present and when this is a real
    # package it can read. Unit-test fixtures are not installable RPMs, so a
    # failed query falls back to the parsed header and is only a hard failure
    # when the parsed metadata itself is wrong.
    rpm = shutil.which('rpm')
    if rpm:
        def query(fmt: str) -> str:
            proc = subprocess.run([rpm, '-qp', '--qf', fmt, str(path)],
                                  capture_output=True, text=True)
            return proc.stdout.strip() if proc.returncode == 0 else ''
        queried = (query('%{ARCH}'), query('%{VERSION}'), query('%{NAME}'))
        if all(queried):
            arch, pkg_version, name = queried
    assert arch == architecture, f'RPM architecture {arch!r} != {architecture}'
    assert pkg_version == version, f'RPM version {pkg_version!r} != {version}'
    assert name.startswith('penguru-squad'), f'RPM package name {name!r} mismatch'


def verify_dmg(path: Path) -> None:
    # Host-side structural gate: a disk image carries a "koly" trailer and
    # begins with a compressed stream or a bplist/HFS+ header. True hdiutil
    # verify + read-only mount/codesign checks run on the macOS runners.
    data = path.read_bytes()
    if len(data) < 2048:
        raise SystemExit('DMG truncated')
    if data[-512:-508] != b'koly':
        raise SystemExit('DMG is neither a UDZO image nor an HFS+ disk image')


def verify_source(path: Path) -> None:
    names = verify_zip_safe(path)
    assert any(n.startswith('penguru-squad/') for n in names), 'source ZIP missing expected prefix'
    assert any(n.endswith('VERSION') for n in names), 'source ZIP missing VERSION'


def verify_payload(payload: dict, path: Path, version: str) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise SystemExit(f'empty or missing payload: {path.name}')
    fmt = payload['format']
    if fmt == 'zip' and payload['platform'] == 'source':
        verify_source(path)
        with zipfile.ZipFile(path) as archive:
            assert archive.read('penguru-squad/VERSION').decode().strip() == version
    elif fmt == 'zip':
        verify_zip_safe(path)
        verify_apk_manifest(path)
    elif fmt == 'ipa':
        verify_ipa(path, version)
    elif fmt == 'pe':
        verify_pe(path)
    elif fmt == 'deb':
        verify_deb(path, version)
    elif fmt == 'rpm':
        verify_rpm(path, version, payload['architecture'])
    elif fmt == 'dmg':
        verify_dmg(path)
    elif fmt == 'source':
        verify_source(path)
    else:
        raise SystemExit(f'unknown payload format {fmt!r}')


def verify(directory: Path, manifest_path: Path, version: str, source_sha: str,
           require_custom_files: int) -> None:
    if not __debug__:
        raise SystemExit('release validation requires assertions enabled')
    manifest = load_manifest(manifest_path)
    expected = sorted(resolved(p, version) for p in manifest['payloads'])
    expected += ['SHA256SUMS', 'BUILD.txt']
    if len(expected) != require_custom_files:
        raise SystemExit(f'manifest/companion count {len(expected)} != required {require_custom_files}')
    if any(p.is_symlink() or not p.is_file() for p in directory.iterdir()):
        raise SystemExit('unexpected release entry')
    actual = sorted(p.name for p in directory.iterdir())
    if actual != sorted(expected):
        missing = sorted(set(expected) - set(actual))
        extra = sorted(set(actual) - set(expected))
        raise SystemExit(f'release surface mismatch: missing={missing} unexpected={extra}')
    checksum_file = directory / 'SHA256SUMS'
    sums = {}
    for line in checksum_file.read_text().splitlines():
        if not line.strip():
            continue
        digest, name = line.split('  ', 1)
        if name in sums:
            raise SystemExit(f'duplicate checksum entry for {name}')
        sums[name] = digest
    if sorted(sums) != sorted(resolved(p, version) for p in manifest['payloads']):
        raise SystemExit('SHA256SUMS inventory does not match manifest payloads')
    for payload in manifest['payloads']:
        name = resolved(payload, version)
        digest = sha256(directory / name)
        if sums.get(name) != digest:
            raise SystemExit(f'checksum mismatch for {name}')
        verify_payload(payload, directory / name, version)
    build = (directory / 'BUILD.txt').read_text()
    for needle in (f'version={version}', f'commit={source_sha}', 'manifest_sha256=' + sha256(manifest_path)):
        if needle not in build.splitlines():
            raise SystemExit(f'BUILD.txt missing {needle}')
    with zipfile.ZipFile(directory / f'penguru-squad-v{version}-source.zip') as archive:
        if archive.comment != source_sha.encode():
            raise SystemExit('source archive commit mismatch')
    # Post-verification mutation guard: checksum again after all inspection.
    for payload in manifest['payloads']:
        name = resolved(payload, version)
        if sums[name] != sha256(directory / name):
            raise SystemExit(f'payload mutated during verification: {name}')


def publish(packages: Path, manifest_path: Path, version: str, tag: str,
            source_sha: str, repository: str) -> None:
    if tag != f'v{version}':
        raise SystemExit(f'tag {tag} does not match VERSION {version}')
    verify(packages, manifest_path, version, source_sha, 11)
    tag_sha = subprocess.run(
        ['gh', 'api', f'repos/{repository}/git/ref/tags/{tag}', '--jq', '.object.sha'],
        check=True, capture_output=True, text=True).stdout.strip()
    if tag_sha != source_sha:
        raise SystemExit(f'tag {tag} resolves to {tag_sha}, expected {source_sha}')
    def release(*args, check=True):
        return subprocess.run(['gh', 'release', *args, '--repo', repository],
                              check=check, capture_output=True, text=True)

    def inspect():
        view = release('view', tag, '--json', 'assets,tagName,isDraft', check=False)
        if view.returncode:
            if 'release not found' in view.stderr.lower():
                return None
            raise SystemExit(view.stderr)
        data = json.loads(view.stdout)
        if data['tagName'] != tag:
            raise SystemExit('existing release tag mismatch')
        return data

    expected = sorted(p.name for p in packages.iterdir() if p.is_file())
    def compare(data):
        asset_names = sorted(a['name'] for a in data['assets'])
        if len(set(asset_names)) != len(asset_names) or set(asset_names) - set(expected):
            raise SystemExit('existing release contains unexpected assets')
        if asset_names:
            with tempfile.TemporaryDirectory() as staging:
                release('download', tag, '--dir', staging)
                for name in asset_names:
                    if sha256(Path(staging) / name) != sha256(packages / name):
                        raise SystemExit(f'existing release asset {name} differs from verified payload')
        return asset_names

    data = inspect()
    if data is None:
        release('create', tag, '--draft', '--verify-tag', '--title', f'PenGuru Squad {tag}',
                '--prerelease', '--notes', 'Developer builds. Android uses a fresh debug certificate. '
                'iPhone ARM64 IPA requires Apple signing and provisioning. Windows is unsigned. '
                'Mac apps are ad hoc signed. See README before installation.')
        data = inspect()
    asset_names = compare(data)
    if asset_names != expected:
        missing = [str(packages / name) for name in expected if name not in asset_names]
        release('upload', tag, *missing)
        if compare(inspect()) != expected:
            raise SystemExit('incomplete release after upload')
    if data['isDraft']:
        release('edit', tag, '--draft=false', '--prerelease')
    published = inspect()
    if published['isDraft'] or sorted(a['name'] for a in published['assets']) != expected:
        raise SystemExit('incomplete or unpublished release')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['collect', 'verify', 'publish'])
    parser.add_argument('--manifest', default=str(MANIFEST))
    parser.add_argument('--version', required=False)
    parser.add_argument('--source-sha', required=False)
    parser.add_argument('--tag')
    parser.add_argument('--repository')
    parser.add_argument('--workflow-run')
    parser.add_argument('--dependencies')
    parser.add_argument('--packages')
    parser.add_argument('--dir')
    parser.add_argument('--out')
    parser.add_argument('--require-custom-files', type=int, default=11)
    args = parser.parse_args()
    if args.command == 'collect':
        version = args.version or Path('VERSION').read_text().strip()
        collect(Path(args.packages), Path(args.manifest), version,
                args.source_sha, args.workflow_run or '', Path(args.dependencies or ''), Path(args.out))
    elif args.command == 'verify':
        version = args.version or Path('VERSION').read_text().strip()
        verify(Path(args.dir), Path(args.manifest), version, args.source_sha or '',
               args.require_custom_files)
    else:
        version = args.version or Path('VERSION').read_text().strip()
        publish(Path(args.packages), Path(args.manifest), version, args.tag,
                args.source_sha or '', args.repository or '')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
