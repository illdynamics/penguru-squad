#!/usr/bin/env bash
# Explicit owner action only. Keep the existing system runtime and trust roots intact.
set -euo pipefail
base=/usr/share/penguru-squad-nuxel
[[ $(uname -m) == aarch64 && $EUID == 0 ]]
test -e /usr/lib/nuxel/nuxel-bridge/api.py
test -x /opt/nuxel-penguru-venv/bin/python3
/opt/nuxel-penguru-venv/bin/python3 -c 'import cryptography, numpy, onnxruntime, tokenizers'
cmp "$base/services/nuxel-penguru/keys/owner-release-public.pem" /etc/nuxel/penguru/manifest-pubkey.pem || { echo 'Missing or different owner key. No changes made.' >&2; exit 1; }
for unit in nuxel-penguru nuxel-penguru-download; do
  if systemctl is-active --quiet "$unit"; then echo 'Turn PenGuru off first.' >&2; exit 1; fi
done
exec python3 "$base/services/nuxel-penguru/tools/install-device.py" --source-root "$base" --worker "$base/runtime/llama/penguru-llama-worker" --runtime-dir "$base/runtime"
