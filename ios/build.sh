#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(tr -d '[:space:]' < VERSION)
python3 portable/build.py
python3 portable/native/build.py --ios
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
app="$work/Payload/PenGuru.app"
mkdir -p "$app"
cp LICENSE "$app/LICENSE"
sips -z 120 120 assets/app-icons/nuxel-pengurusquad-applogo.png --out "$app/Icon60@2x.png"
sips -z 180 180 assets/app-icons/nuxel-pengurusquad-applogo.png --out "$app/Icon60@3x.png"
cp dist/native/llama-LICENSE "$app/"
cp dist/models.json "$app/"
cp dist/portable.html "$app/"
sdk=$(xcrun --sdk iphoneos --show-sdk-path)
xcrun --sdk iphoneos swiftc -swift-version 5 -parse-as-library -O -sdk "$sdk" -target arm64-apple-ios16.0 -module-name PenGuru ios/PenGuru.swift ios/Voice.swift ios/Models.swift -import-objc-header portable/native/engine.h dist/native/libpenguru.a -lc++ -o "$app/PenGuru"
python3 - "$app" "$version" <<'PY'
import plistlib,sys
from pathlib import Path
p=Path(sys.argv[1])
version=sys.argv[2]
info=dict(CFBundleIdentifier='org.nuxel.penguru', CFBundleName='PenGuru',CFBundleDisplayName='PenGuru Squad',
                  CFBundlePackageType='APPL',CFBundleExecutable='PenGuru',CFBundleVersion=version,
          CFBundleShortVersionString=version,CFBundleInfoDictionaryVersion='6.0',
          CFBundleSupportedPlatforms=['iPhoneOS'],LSRequiresIPhoneOS=True,MinimumOSVersion='16.0',
          NSMicrophoneUsageDescription='Listen when you tap Listen in PenGuru.',
          NSSpeechRecognitionUsageDescription='Transcribe voice commands on this device.',
          CFBundleIcons=dict(CFBundlePrimaryIcon=dict(CFBundleIconFiles=['Icon60'])),
          UIDeviceFamily=[1],UILaunchScreen={},UIRequiredDeviceCapabilities=['arm64'],
          UISupportedInterfaceOrientations=['UIInterfaceOrientationPortrait'])
(p/'Info.plist').write_bytes(plistlib.dumps(info))
PY
plutil -lint "$app/Info.plist"
test -x "$app/PenGuru" && test -s "$app/portable.html" || exit 1
lipo "$app/PenGuru" -verify_arch arm64
if codesign -dv "$app/PenGuru" 2>/dev/null; then codesign --remove-signature "$app/PenGuru"; fi
out="$PWD/dist/penguru-squad-${version}-iphone-arm64-unsigned.ipa"
rm -f "$out"
(cd "$work"; zip -qr "$out" Payload)
unzip -tq "$out"
