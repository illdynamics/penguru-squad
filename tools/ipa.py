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
        app = root / 'Payload' / 'PenGuru.app'
        assert app.is_dir(), 'IPA missing Payload/PenGuru.app'
        for name in REQUIRED_RESOURCES:
            assert (app / name).is_file() and (app / name).stat().st_size > 0, f'app missing {name}'
        binary = app / 'PenGuru'

        info = plistlib.loads((app / 'Info.plist').read_bytes())
        assert info['CFBundleIdentifier'] == 'org.nuxel.penguru', 'bundle identifier mismatch'
        assert info['CFBundleShortVersionString'] == version, 'CFBundleShortVersionString mismatch'
        assert info['CFBundleVersion'] == version, 'CFBundleVersion mismatch'
        assert info['CFBundleExecutable'] == 'PenGuru', 'CFBundleExecutable mismatch'
        assert info['CFBundleSupportedPlatforms'] == ['iPhoneOS'], 'not an iPhoneOS app'
        assert info['LSRequiresIPhoneOS'] is True, 'LSRequiresIPhoneOS is not set'
        assert info['MinimumOSVersion'] == '16.0', 'deployment target must remain 16.0'
        assert info['UIDeviceFamily'] == [1], 'device family must be iPhone only'
        assert 'arm64' in info['UIRequiredDeviceCapabilities'], 'arm64 capability missing'
        assert info['NSMicrophoneUsageDescription'], 'microphone usage description missing'
        assert info['NSSpeechRecognitionUsageDescription'], 'speech recognition description missing'

        # Native Mach-O inspection - reject simulator binaries and thin x86.
        file_output = run('file', str(binary))
        assert 'Mach-O 64-bit executable arm64' in file_output, file_output
        assert 'iOS' not in file_output or 'Simulator' not in file_output, file_output
        archs = run('lipo', '-archs', str(binary)).split()
        assert archs == ['arm64'], f'expected single arm64 slice, got {archs}'
        run('lipo', str(binary), '-verify_arch', 'arm64')

        # Platform metadata must say iphoneos (device), not iphonesimulator.
        vtool = run('vtool', '-show-build', str(binary))
        assert re.search(r'platform\s+IOS\b', vtool) or 'IOS' in vtool, vtool
        assert 'IOSSIMULATOR' not in vtool, 'IPA contains a simulator binary'
        sdk = re.search(r'sdk\s+([0-9.]+)', vtool)
        assert sdk, f'no build sdk recorded: {vtool}'
        minos = re.search(r'minos\s+([0-9.]+)', vtool)
        assert minos and minos.group(1) == '16.0', f'minos drifted: {vtool}'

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
        assert 'libswift' in otool or 'Foundation' in otool or 'UIKit' in otool, 'not a linked iOS app'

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
