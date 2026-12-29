#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
for t in services/nuxel-penguru/tests/test*.py; do python3 "$t"; done
python3 tests/controller.py
for file in pwa/nuxel-apps/{settings,penguru}/*.js pwa/nuxel-common/bridge.js android/assets/public/pwa/{nuxel-apps/penguru,nuxel-common}/*.js; do node --check "$file"; done
node tests/ui.mjs
node tests/downloads.mjs
python3 tests/parity.py
for f in android/penguru-squad/scripts/*.sh packaging/*.sh ios/*.sh; do bash -n "$f"; done
bash android/penguru-squad/scripts/stage-web.sh >/dev/null
python3 tests/android.py
node android/assets/public/pwa/nuxel-apps/penguru/test-downloads.mjs
node android/assets/public/pwa/nuxel-apps/penguru/test-voice.mjs
python3 tests/voice.py
python3 portable/build.py
python3 tests/portable.py
node tests/portable.mjs
node tests/handsfree.mjs
python3 tests/bridge.py
python3 tests/recovery.py
