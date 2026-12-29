#!/usr/bin/env bash
# Run only on an ephemeral CI runner with a newly created AVD.
set -euo pipefail
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
image='system-images;android-35;google_apis;x86_64'
sdkmanager --sdk_root="$ANDROID_HOME" 'emulator' 'platform-tools' "$image"
echo no | avdmanager create avd --name squad-ci --package "$image"
if [[ ! -w /dev/kvm ]]; then
  sudo apt-get install -y acl
  sudo setfacl -m "u:$(id -un):rw" /dev/kvm
fi
emulator -avd squad-ci -no-window -no-audio -no-snapshot -no-boot-anim -gpu swiftshader -port 5556 > "$RUNNER_TEMP/emulator.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
export ANDROID_SERIAL=emulator-5556
adb start-server
timeout 300 bash -c 'until [[ $(adb shell getprop sys.boot_completed 2>/dev/null | tr -d "\r") == 1 ]]; do sleep 3; done' || { tail -80 "$RUNNER_TEMP/emulator.log"; exit 1; }
timeout 60 adb install dist/android/penguru-squad-debug.apk
timeout 30 adb shell am start -W -n org.nuxel.penguru/.MainActivity | grep -F 'Status: ok'
sleep 5
adb shell pidof org.nuxel.penguru
