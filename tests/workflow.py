"""Workflow, manifest and artifact-collection regression tests.

These tests exercise the real tools/release_manifest.py code paths that CI
runs, including the CI-artifact -> versioned-filename normalization, rather
than merely grepping workflow source for expected strings.
"""
from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import release_manifest as rm  # noqa: E402

VERSION = (ROOT / 'VERSION').read_text().strip()
doc = yaml.safe_load((ROOT / '.github/workflows/build.yml').read_text())
jobs = doc['jobs']
text = (ROOT / '.github/workflows/build.yml').read_text()

# --- Version-independent release authorization -----------------------------
assert set(jobs) == {'identity', 'verify', 'android', 'linux_deb', 'linux_rpm',
                     'nuxel', 'windows', 'iphone', 'mac', 'integrity', 'release',
                     'verify_published'}
# No hardcoded version strings may appear in the workflow.
import re
assert not re.search(r'v0\.\d', text), 'workflow hardcodes a release version'
assert 'Publish verified v' not in text, 'commit-message gate must not exist'
assert jobs['identity']['outputs']['version'] == '${{ steps.identity.outputs.version }}'
assert jobs['identity']['outputs']['tag'] == '${{ steps.identity.outputs.tag }}'
identity = jobs['identity']['steps'][1]['run']
assert 'tag="v$version"' in identity
assert 'refs/tags/$tag' in identity
assert "inputs.release }}" in identity
assert "needs.identity.outputs.should_release == 'true'" in jobs['release']['if']
assert "needs.identity.outputs.tag" in jobs['release']['if']
assert jobs['release']['needs'] == ['identity', 'integrity']
assert jobs['verify_published']['needs'] == ['identity', 'release']
assert set(jobs['integrity']['needs']) == {'identity', 'verify', 'android', 'linux_deb',
                                           'linux_rpm', 'nuxel', 'windows', 'mac', 'iphone'}
assert 'if' not in jobs['integrity']
assert 'cancel-in-progress: false' in jobs['release'].get('concurrency', {}) or \
       jobs['release']['concurrency']['cancel-in-progress'] is False

# --- Independent iPhone target --------------------------------------------
iphone = jobs['iphone']
assert iphone['name'] == 'iPhone ARM64 IPA'
assert iphone['runs-on'] in ('macos-26', 'macos-15')
assert any(step.get('with', {}).get('name') == 'release-iphone-arm64-ipa' and
           step['with'].get('if-no-files-found') == 'error' for step in iphone['steps'])
iphone_build = next(s['run'] for s in iphone['steps'] if 'ios/build.sh' in s.get('run', ''))
iphone_cert = next(s['run'] for s in iphone['steps'] if 'tools/ipa.py' in s.get('run', ''))
assert 'iphone-arm64-unsigned.ipa' in iphone_build
upload = next(s['with']['path'] for s in iphone['steps'] if 'upload-artifact' in s.get('uses', ''))
assert f'cp "$built_ipa" {upload}' in iphone_build
assert f'ipa="$WORKSPACE/{upload}"' in iphone_cert
# Mac DMG must not carry the iPhone build any more.
assert not any('ios/build.sh' in s.get('run', '') for s in jobs['mac']['steps'])

# --- Display names ---------------------------------------------------------
assert jobs['linux_deb']['name'] == 'Linux x86_64 DEB'
assert jobs['linux_rpm']['name'] == 'Linux x86_64 RPM'
assert jobs['nuxel']['name'] == 'Nuxel ARM64 RPM'
assert jobs['windows']['name'] == 'Windows x86_64 EXE'
assert jobs['android']['name'] == 'Android ARM64 APK'
assert jobs['integrity']['name'] == 'Release Integrity'
assert jobs['release']['name'] == 'Publish Release'
assert jobs['verify_published']['name'] == 'Verify Published Release'

# --- Actions pinned, shell syntax valid ------------------------------------
for name, job in jobs.items():
    for step in job['steps']:
        if 'uses' in step:
            assert re.fullmatch(r'actions/[a-z-]+@[0-9a-f]{40}', step['uses']), step['uses']
        if 'run' in step and name != 'windows' and not (name == 'linux_rpm' and step.get('uses')):
            script = re.sub(r'\$\{\{[^}]*\}\}', 'test', step['run'])
            subprocess.run(['bash', '-n'], input=script, text=True, check=True)

# --- DMG staging contract --------------------------------------------------
mac = jobs['mac']
assert {m['arch']: m['runner'] for m in mac['strategy']['matrix']['include']} == {
    'arm64': 'macos-15', 'x86_64': 'macos-15-intel'}
dmg = next(s['run'] for s in mac['steps'] if 'hdiutil create' in s.get('run', ''))
for needle in ('Applications', 'hdiutil verify', 'hdiutil attach', 'hdiutil detach',
               'readlink', 'codesign --verify', '--check', 'LICENSE-llama.txt'):
    assert needle in dmg, needle
assert 'Skipping' not in dmg

# --- Manifest is authoritative --------------------------------------------
manifest = rm.load_manifest(ROOT / 'tools/release-manifest.json')
names = [rm.resolved(p, VERSION) for p in manifest['payloads']]
assert len(names) == 9
expected_names = {
    f'penguru-squad-v{VERSION}-android-arm64.apk',
    f'penguru-squad-v{VERSION}-linux-x86_64.deb',
    f'penguru-squad-v{VERSION}-linux-x86_64.rpm',
    f'penguru-squad-v{VERSION}-nuxel-arm64.rpm',
    f'penguru-squad-v{VERSION}-windows-x86_64.exe',
    f'penguru-squad-v{VERSION}-mac-intel.dmg',
    f'penguru-squad-v{VERSION}-mac-silicon.dmg',
    f'penguru-squad-v{VERSION}-iphone-arm64-unsigned.ipa',
    f'penguru-squad-v{VERSION}-source.zip',
}
assert set(names) == expected_names
assert {p['architecture'] for p in manifest['payloads']} >= {
    'amd64', 'x86_64', 'aarch64', 'arm64', 'AMD64', 'source'}
# Every CI upload artifact must be declared by the manifest and vice versa.
uploaded = set()
for job in jobs.values():
    for step in job.get('steps', []):
        if str(step.get('uses', '')).startswith('actions/upload-artifact@'):
            uploaded.add(step['with']['name'])
uploaded |= {'release-mac-x86_64-dmg', 'release-mac-arm64-dmg'}
assert {p['artifact'] for p in manifest['payloads']} <= uploaded, uploaded
assert set(rm.SHORT_NAMES) == {p['artifact'] for p in manifest['payloads']}

# --- Version-independent artifact collection, end to end -------------------

def _tar_control(version: str) -> bytes:
    import io
    import tarfile
    control = (f'Package: penguru-squad\nVersion: {version}\nArchitecture: amd64\n'
               f'Depends: python3 (>= 3.10), xdg-utils\n').encode()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as tar:
        info = tarfile.TarInfo('./control')
        info.size = len(control)
        tar.addfile(info, io.BytesIO(control))
    return buf.getvalue()


def _ar(members: dict[str, bytes]) -> bytes:
    out = b'!<arch>\n'
    for name, body in members.items():
        header = (name + '/').ljust(16) + '0'.ljust(12) + '0'.ljust(6) + '0'.ljust(6) + \
                 '100644'.ljust(8) + str(len(body)).ljust(10) + '`\n'
        out += header.encode() + body
        if len(body) % 2:
            out += b'\n'
    return out


def deb_bytes(version: str) -> bytes:
    return _ar({'debian-binary': b'2.0\n',
                'control.tar.gz': _tar_control(version),
                'data.tar.gz': _tar_control(version)})


def _rpm_header(entries: list[tuple[int, int, int, int]], store: bytes) -> bytes:
    out = b'\x8e\xad\xe8\x01\x00\x00\x00\x00'
    out += struct.pack('>II', len(entries), len(store))
    for tag, typ, off, count in entries:
        out += struct.pack('>IIII', tag, typ, off, count)
    return out + store


def rpm_bytes(version: str, arch: str) -> bytes:
    lead = b'\xed\xab\xee\xdb' + b'\x00' * 92
    # Signature header, 8-byte aligned within the blob after the 96-byte lead.
    sig = _rpm_header([], b'')
    blob = lead + sig
    while len(blob) % 8:
        blob += b'\x00'
    entries = []
    store = b''
    for tag, value in ((1000, 'penguru-squad'), (1001, version), (1022, arch)):
        entries.append((tag, 6, len(store), 1))
        store += value.encode() + b'\x00'
    return blob + _rpm_header(entries, store) + b'\x00' * 16


def plain_zip(members: dict[str, bytes]) -> bytes:
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as archive:
        archive.comment = b'deadbeef'
        for name, data in members.items():
            if name.endswith('/PenGuru'):
                name = zipfile.ZipInfo(name)
                name.external_attr = 0o100755 << 16
            archive.writestr(name, data)
    buf.seek(0)
    return buf.read()


def macho_bytes() -> bytes:
    # 64-bit little-endian Mach-O with ARM64 cputype.
    return struct.pack('<14I', 0xfeedfacf, 0x0100000c, 0, 2, 1, 24, 0, 0,
                       0x32, 24, 2, 16 << 16, 26 << 16, 0)


def apk_bytes(version: str) -> bytes:
    manifest_xml = (f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
                    f'package="org.nuxel.penguru" android:versionName="{version}" '
                    f'android:versionCode="1"/>').encode()
    return plain_zip({
        'AndroidManifest.xml': manifest_xml,
        'classes.dex': b'dex',
        'lib/arm64-v8a/libpenguru.so': b'so',
    })


def ipa_bytes(version: str) -> bytes:
    import plistlib
    info = dict(CFBundleIdentifier='org.nuxel.penguru', CFBundleExecutable='PenGuru',
                CFBundleShortVersionString=version, CFBundleVersion=version,
                LSRequiresIPhoneOS=True, MinimumOSVersion='16.0',
                NSMicrophoneUsageDescription='m', NSSpeechRecognitionUsageDescription='s')
    members = {f'Payload/PenGuru.app/{name}': b'resource'
               for name in ('portable.html', 'models.json', 'llama-LICENSE', 'LICENSE', 'Icon60@2x.png', 'Icon60@3x.png')}
    members['Payload/PenGuru.app/Info.plist'] = plistlib.dumps(info)
    members['Payload/PenGuru.app/PenGuru'] = macho_bytes()
    return plain_zip(members)


def source_bytes() -> bytes:
    return plain_zip({'penguru-squad/VERSION': VERSION})


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    packages = root / 'packages'
    packages.mkdir()
    manifest_path = root / 'release-manifest.json'
    shutil.copy(ROOT / 'tools/release-manifest.json', manifest_path)
    (root / 'VERSION').write_text(VERSION)
    (root / 'docs').mkdir()
    dep = ROOT / f'docs/DEPENDENCIES-v{VERSION}.txt'
    (root / f'docs/DEPENDENCIES-v{VERSION}.txt').write_bytes(dep.read_bytes())

    # Upload the SHORT CI filenames, exactly as the individual jobs do.
    (packages / 'android-arm64.apk').write_bytes(apk_bytes(VERSION))
    (packages / 'linux-deb.deb').write_bytes(deb_bytes(VERSION))
    (packages / 'linux-rpm.rpm').write_bytes(rpm_bytes(VERSION, 'x86_64'))
    (packages / 'nuxel-arm64.rpm').write_bytes(rpm_bytes(VERSION, 'aarch64'))
    (packages / 'windows-x86_64.exe').write_bytes(
        b'MZ' + b'\x00' * 58 + struct.pack('<I', 0x40) + b'PE\x00\x00' +
        struct.pack('<H', 0x8664) + b'\x00' * 32)
    for suffix in ('mac-intel.dmg', 'mac-silicon.dmg'):
        dmg = bytearray(2048)
        dmg[-512:-508] = b'koly'
        dmg[:len(suffix)] = suffix.encode()
        dmg[2046:2048] = b'k\x00'
        (packages / suffix).write_bytes(bytes(dmg))
    (packages / 'iphone-arm64-unsigned.ipa').write_bytes(ipa_bytes(VERSION))
    (packages / 'source.zip').write_bytes(source_bytes())

    download = next(step['with'] for step in jobs['integrity']['steps'] if 'download-artifact' in step.get('uses',''))
    assert download['merge-multiple'] is False
    collect_step = next(step['run'] for step in jobs['integrity']['steps'] if 'release_manifest.py collect' in step.get('run',''))
    assert '--packages incoming' in collect_step and '--out packages' in collect_step
    assert download['path'] == 'incoming'
    for artifact, short in rm.SHORT_NAMES.items():
        (packages / artifact).mkdir()
        (packages / short).rename(packages / artifact / short)
    rm.collect(packages, manifest_path, VERSION, 'deadbeef', 'https://example.invalid/run/1',
               root / f'docs/DEPENDENCIES-v{VERSION}.txt', root / 'out')
    out = root / 'out'
    produced = sorted(p.name for p in out.iterdir())
    assert produced == sorted(names + ['SHA256SUMS', 'BUILD.txt']), produced
    sums = (out / 'SHA256SUMS').read_text().splitlines()
    assert len(sums) == 9
    checked = {line.split('  ', 1)[1] for line in sums}
    assert len(checked) == 9 and checked == set(names)
    build = (out / 'BUILD.txt').read_text()
    assert f'version={VERSION}' in build and f'commit=deadbeef' in build
    # Independently re-verify the whole surface with the same gate CI runs.
    rm.verify(out, manifest_path, VERSION, 'deadbeef', 11)

    # Simulate the GitHub CLI while exercising real local verification and file IO.
    from unittest.mock import patch
    remote = {}
    state = dict(exists=False, draft=True, uploads=0)
    tag = 'v' + VERSION
    def github(cmd, **kwargs):
        if cmd[1] == 'api':
            return subprocess.CompletedProcess(cmd, 0, 'deadbeef')
        action = cmd[2]
        if action == 'view':
            if not state['exists']:
                return subprocess.CompletedProcess(cmd, 1, '', 'release not found')
            data = dict(tagName=tag, isDraft=state['draft'], assets=[dict(name=n) for n in remote])
            return subprocess.CompletedProcess(cmd, 0, json.dumps(data))
        if action == 'create':
            assert '--draft' in cmd and '--verify-tag' in cmd
            state['exists'] = True
        elif action == 'upload':
            state['uploads'] += 1
            for f in cmd[4:cmd.index('--repo')]:
                assert Path(f).name not in remote
                remote[Path(f).name] = Path(f).read_bytes()
        elif action == 'download':
            for n, body in remote.items():
                (Path(cmd[cmd.index('--dir')+1]) / n).write_bytes(body)
        elif action == 'edit':
            assert len(remote) == 11 and '--draft=false' in cmd
            state['draft'] = False
        else:
            raise AssertionError(cmd)
    def publish():
        rm.publish(out, manifest_path, VERSION, tag, 'deadbeef', 'test/fixture')
    with patch.object(rm.subprocess, 'run', side_effect=github), patch.object(rm.shutil, 'which', return_value=None):
        publish()
        publish()
        assert state['uploads'] == 1
        del remote[next(n for n in remote if n.endswith('.ipa'))]
        publish()
        assert state['uploads'] == 2 and len(remote) == 11
        remote['SHA256SUMS'] = b'conflict'
        try:
            publish()
        except SystemExit as exc:
            assert 'differs from verified payload' in str(exc)
        else:
            raise AssertionError('conflicting checksum accepted')
        assert state['uploads'] == 2

    # A re-collect must fail if a required CI artifact is missing (no silent skip).
    (packages / 'release-iphone-arm64-ipa' / 'iphone-arm64-unsigned.ipa').unlink()
    try:
        rm.collect(packages, manifest_path, VERSION, 'deadbeef', 'run', root / 'VERSION',
                   root / 'out2')
    except SystemExit as exc:
        assert 'missing CI artifact' in str(exc)
    else:
        raise AssertionError('collect silently tolerated a missing IPA')

# --- Publication recovery semantics (unit-level, no network) ---------------
assert hasattr(rm, 'publish')
source = (ROOT / 'tools/release_manifest.py').read_text()
assert 'existing release' in source and 'differs from verified payload' in source
assert 'asset_names != expected' in source

print('Workflow YAML, version-independent release gate, iPhone job, DMG staging,')
print('manifest authority and real artifact-collection integration PASS')
