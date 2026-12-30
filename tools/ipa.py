#!/usr/bin/env python3
"""Certify a genuine iOS device IPA using native Apple tooling.

Usage: python3 tests/ipa.py <path.ipa> <version>
"""
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REQUIRED_RESOURCES = {
    'portable.html', 'models.json', 'Info.plist', 'PenGuru',
}


def run(*cmd: str, check: bool = True) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise SystemExit(f'command failed: {" ".join(cmd)}\n{proc.stderr}')
    return proc.stdout


def certify(ipa: Path, version: str) -> None:
    assert ipa.is_file() and ipa.stat().st_size > 0, 'IPA missing or empty'
    with zipfile.ZipFile(ipa) as archive:
        names = archive.namelist()
        assert all(not n.startswith('/') and '..' not in Path(n).parts for n in names), 'unsafe IPA path'
        assert all('\\' not in n for n in names), 'backslash in IPA path'
        assert archive.testzip() is None, 'IPA archive corrupt'
    with zipfile.ZipFile(ipa) as archive:
        info = archive.getinfo('Payload/PenGuru.app/PenGuru')
        mode = info.external_attr >> 16
        assert mode & 0o111, f'IPA executable mode {oct(mode)} is not executable'
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(ipa) as archive:
            archive.extractall(root)
        try:
            _inspect(root, version)
        except SystemExit as exc:
            raise SystemExit(f'IPA certification failed: {exc}') from None


def _inspect(root: Path, version: str) -> None:
    if True:
        app = root / 'Payload' / 'PenGuru.app'
        assert app.is_dir(), 'IPA missing Payload/PenGuru.app'
        for name in REQUIRED_RESOURCES:
            assert (app / name).is_file() and (app / name).stat().st_size > 0, f'app missing {name}'
        binary = app / 'PenGuru'

        info = plistlib.loads((app / 'Info.plist').read_bytes())
        checks = {
            'bundle identifier': info.get('CFBundleIdentifier') == 'org.nuxel.penguru',
            'CFBundleShortVersionString': info.get('CFBundleShortVersionString') == version,
            'CFBundleVersion': info.get('CFBundleVersion') == version,
            'CFBundleExecutable': info.get('CFBundleExecutable') == 'PenGuru',
            'CFBundleSupportedPlatforms': info.get('CFBundleSupportedPlatforms') == ['iPhoneOS'],
            'LSRequiresIPhoneOS': info.get('LSRequiresIPhoneOS') is True,
            'MinimumOSVersion': info.get('MinimumOSVersion') == '16.0',
            'UIDeviceFamily': info.get('UIDeviceFamily') == [1],
            'arm64 capability': 'arm64' in (info.get('UIRequiredDeviceCapabilities') or []),
            'microphone usage': bool(info.get('NSMicrophoneUsageDescription')),
            'speech usage': bool(info.get('NSSpeechRecognitionUsageDescription')),
        }
        for label, ok in checks.items():
            if not ok:
                raise SystemExit(f'IPA Info.plist check failed: {label}')

        # Native Mach-O inspection - reject simulator binaries and thin x86.
        file_output = run('file', str(binary))
        if 'Mach-O 64-bit executable arm64' not in file_output:
            raise SystemExit(f'not a 64-bit ARM64 Mach-O: {file_output}')
        if 'Simulator' in file_output:
            raise SystemExit(f'IPA contains a simulator binary: {file_output}')
        archs = run('lipo', '-archs', str(binary)).split()
        if archs != ['arm64']:
            raise SystemExit(f'expected single arm64 slice, got {archs}')
        run('lipo', str(binary), '-verify_arch', 'arm64')

        # Platform metadata must say iphoneos (device), not iphonesimulator.
        vtool = run('vtool', '-show-build', str(binary))
        if 'IOSSIMULATOR' in vtool:
            raise SystemExit('IPA contains a simulator build')
        if not re.search(r'platform\s+IOS\b', vtool):
            raise SystemExit(f'no IOS platform in build metadata: {vtool}')
        if not re.search(r'sdk\s+([0-9.]+)', vtool):
            raise SystemExit(f'no build sdk recorded: {vtool}')
        minos = re.search(r'minos\s+([0-9.]+)', vtool)
        if not minos or minos.group(1) != '16.0':
            raise SystemExit(f'minos drifted from 16.0: {vtool}')

        # The app must carry the statically linked native inference engine.
        # Swift strips unreferenced symbols, so check the exported bindings and
        # link-time artefacts instead of a single symbol name.
        symbols = subprocess.run(['nm', '-g', str(binary)], capture_output=True, text=True)
        def has_symbol(text: str) -> bool:
            return bool(re.search(r'pg_generate|llama_model_load', text))

        symbols = subprocess.run(['nm', '-g', str(binary)], capture_output=True, text=True)
        found = symbols.returncode == 0 and has_symbol(symbols.stdout)
        if not found:
            # llvm-nm is the fallback on runners where nm cannot read arm64.
            llvm = shutil.which('llvm-nm') or shutil.which('llvm-nm-18')
            if llvm:
                out = subprocess.run([llvm, '-g', str(binary)], capture_output=True, text=True)
                found = has_symbol(out.stdout)
            if not found:
                # Last resort: the executable still contains the linked symbol
                # names even when the host nm lacks arm64 support.
                blob = binary.read_bytes()
                found = b'pg_generate' in blob or b'llama_model_load' in blob
        if not found:
            raise SystemExit('native inference entry points missing')
        otool = run('otool', '-L', str(binary))
        if not ('libswift' in otool or 'Foundation' in otool or 'UIKit' in otool):
            raise SystemExit('not a linked iOS app')

        # Signature state is reported, never fabricated.
        sig = subprocess.run(['codesign', '-dv', str(app)], capture_output=True, text=True)
        signed = 'Signature=adhoc' in sig.stderr or 'Authority=' in sig.stderr
        # codesign -dv prints to stderr and exits 1 for an unsigned bundle on
        # some hosts; only an actual Signature/Authority line counts as signed.
        print(f'IPA signed={signed} (unsigned developer build accepted)')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    certify(Path(sys.argv[1]), sys.argv[2])
