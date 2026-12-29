"""Opt-in systemd user session. All actions require an existing launcher grant."""
import base64
import fcntl
import http.client
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time
import wave

WAKE = re.compile(r'^\s*(?:hey\s+)?pen[ -]?guru\b[\s.,!?-]*(.*)$', re.I)


def rpc(verb, **params):
    grant = Path(os.environ["CREDENTIALS_DIRECTORY"], "launcher").read_text().strip()
    if not grant or len(grant) > 8192:
        raise PermissionError()
    connection = http.client.HTTPConnection("127.0.0.1", 8080, timeout=90)
    try:
        body = json.dumps(dict(app_id="org.nuxel.PenGuru", namespace="penguru", verb=verb, params=params))
        connection.request("POST", "/api/v1/rpc", body, {"Authorization": "Bearer " + grant,
                           "Content-Type": "application/json", "X-Nuxel-Bridge-Version": "1"})
        response = connection.getresponse()
        if response.status in (401, 403):
            raise PermissionError()
        if response.status != 200:
            raise OSError("bridge unavailable")
        data = json.loads(response.read(1048576))
        result = data.get("result", data)
        if result.get("ok") is not True:
            if result.get("error") in ("disabled", "launcher_identity_required", "not_owner"):
                raise PermissionError()
            raise ValueError("RPC rejected")
        return result
    finally:
        connection.close()


def state(label):
    address = os.getenv("NOTIFY_SOCKET")
    if address:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.sendto(("STATUS=" + label).encode(), address.replace("@", "\0", 1) if address.startswith("@") else address)
    print(label, flush=True)


def capture():
    raw = subprocess.run(["arecord", "-q", "-t", "raw", "-r", "16000", "-f", "S16_LE",
                          "-c", "1", "-d", "5"], timeout=9, check=True, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL).stdout
    if len(raw) != 160000:
        raise OSError("short capture")
    if max(map(abs, memoryview(raw).cast("h"))) < 260:
        return None
    data = io.BytesIO()
    with wave.open(data, "wb") as stream:
        stream.setparams((1, 2, 16000, 0, "NONE", ""))
        stream.writeframes(raw)
    return base64.b64encode(data.getvalue()).decode()


def permitted():
    return rpc("get_beak")["config"].get("continuous_listening_enabled") is True


def turn():
    if not permitted():
        return False
    state("Listening · systemctl --user stop penguru-listen")
    audio = capture()
    if not audio:
        return True
    if not permitted():
        return False
    state("Recognizing · microphone closed")
    match = WAKE.fullmatch(rpc("transcribe", audio=audio)["text"])
    if not match or not match[1]:
        return True
    text = re.sub(r"[\[(](?:music|silence|blank[_ ]audio|inaudible|noise|applause|laughter|background noise)[\])]", " ", match[1], flags=re.I).strip()
    if not re.search(r"\w", text) or re.fullmatch(r"(?:music|silence|blank[_ ]audio|inaudible|noise|applause|laughter|background noise)[.!?]*", text, re.I):
        return True
    if text.lower().rstrip(".!?") in ("stop", "stop listening", "cancel"):
        return False
    if not permitted():
        return False
    role = re.match(r"^(code|chat)(?:\s*bird)?[\s,:-]+(.+)$", text, re.I)
    state("Processing · microphone closed")
    request = rpc("submit", text=role[2] if role else text,
                  route_override=role[1].upper() if role else None)["request_id"]
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        reply = rpc("get", request_id=request)["request"]
        if reply["status"] in ("error", "cancelled", "awaiting_user"):
            return True
        if reply["status"] == "done":
            config = rpc("get_beak")["config"]
            if config.get("continuous_listening_enabled") is not True:
                return False
            if reply.get("output") and config.get("talkback_enabled") is True:
                state("Playing reply · microphone closed")
                wav = base64.b64decode(rpc("speak", text=reply["output"][:600])["audio_base64"], validate=True)
                subprocess.run(["aplay", "-q", "-t", "wav"], input=wav, timeout=60, check=True,
                               stderr=subprocess.DEVNULL)
                time.sleep(.8)
            return True
        time.sleep(.5)
    rpc("cancel", request_id=request)
    return True


def main():
    if os.getuid() == 0:
        raise SystemExit("Run under the audio owner's user manager")
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    if not runtime.is_dir():
        raise SystemExit("XDG_RUNTIME_DIR is unavailable")
    lock = os.open(runtime / "penguru-listen.lock",
                   os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    # Publish a private, owner-scoped session marker so the user manager and
    # the UI can show that the explicitly authorized listener is alive. The
    # grant itself stays in the systemd credential directory, never here.
    marker = runtime / "penguru-listen.session"
    try:
        marker.write_text(json.dumps({"pid": os.getpid(), "started": time.time(),
                                      "state": "listening"}), encoding="utf-8")
        os.chmod(marker, 0o600)
    except OSError:
        marker = None
    delay = 1
    try:
        while True:
            try:
                if not turn():
                    break
                delay = 1
            except PermissionError:
                break
            except (OSError, ValueError, KeyError, subprocess.SubprocessError, http.client.HTTPException):
                state("Audio or service unavailable · microphone closed")
                time.sleep(delay)
                delay = min(delay * 2, 30)
    finally:
        if marker is not None:
            try:
                marker.unlink()
            except OSError:
                pass
        os.close(lock)
    state("Stopped")


if __name__ == "__main__":
    main()
