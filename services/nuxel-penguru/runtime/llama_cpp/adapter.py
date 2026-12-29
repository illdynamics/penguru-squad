#!/usr/bin/env python3
"""llama.cpp runtime adapter: drives the unprivileged GGUF worker.

No TCP listener.  The worker is a bounded child process with:
  * only the package directory mounted/visible (the parent enforces paths),
  * no network namespace access (systemd-run --property=PrivateNetwork=yes),
  * memory/CPU/task limits,
  * no broker credentials passed through the environment.
"""
from __future__ import annotations

import json
from collections import deque
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from typing import Any, Dict, Iterator, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
SVC = os.path.abspath(os.path.join(HERE, "..", ".."))
if SVC not in sys.path:
    sys.path.insert(0, SVC)

from common.runtime_api import (  # noqa: E402
    ENGINE_LLAMA, DeviceProfile, GenerationOptions, InferenceEvent,
    InferenceRuntime, RuntimeError_, RuntimeProfile)

WORKER = os.environ.get("NUXEL_LLAMA_WORKER",
                         os.path.join(HERE, "penguru-llama-worker"))
ALLOWED_ENV = ("PATH", "LANG", "LC_ALL", "TZ")


class LlamaCppRuntime(InferenceRuntime):
    engine = ENGINE_LLAMA
    package_format = "GGUF"

    def __init__(self, lib_path: Optional[str] = None,
                 runner: Optional[str] = None):
        self.lib_path = lib_path or os.environ.get(
            "NUXEL_LLAMA_LIB", "/opt/nuxel-llama/libllama.so")
        self.runner = runner if runner is not None else self._systemd_run()
        self._proc: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()
        self._loaded: Optional[Dict[str, Any]] = None
        self._generating = False
        self._request_id = None
        self._cancelled = False
        self._last: Optional[Dict[str, Any]] = None
        self._last_status: Optional[int] = None

    @staticmethod
    def _systemd_run() -> bool:
        if os.environ.get("NUXEL_PENGURU_NO_SYSTEMD_RUN") == "1":
            return False
        return (os.path.exists("/run/systemd/system")
                and shutil.which("systemd-run") is not None)

    # ---- contract -------------------------------------------------------
    def probe(self, device: DeviceProfile, profile: RuntimeProfile) -> Dict[str, Any]:
        ok_lib = os.path.isfile(self.lib_path) and os.access(self.lib_path, os.R_OK)
        ok_worker = os.path.isfile(WORKER) and os.access(WORKER, os.X_OK)
        return {
            "engine": self.engine,
            "package_format": self.package_format,
            "available": bool(ok_lib and ok_worker),
            "lib_path": self.lib_path,
            "providers": ["CPU"] if ok_lib else [],
            "provider": "CPU",
            "sandbox": "systemd-run-private-network" if self.runner else "none",
            "error": None if ok_lib and ok_worker else "runtime or worker missing",
        }

    def _base_cmd(self, limit_bytes: int) -> List[str]:
        cmd = [WORKER]
        if not self.runner:
            return cmd
        props = [
            "--unit=penguru-worker-%d" % int(time.time() * 1000),
            "--property=PrivateNetwork=yes",
            "--property=NoNewPrivileges=yes",
            "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only",
            "--property=ReadWritePaths=-/var/lib/nuxel-penguru",
            "--property=RestrictAddressFamilies=AF_UNIX",
            "--property=Nice=5",
        ]
        if limit_bytes > 0:
            props.append("--property=MemoryMax=%d" % int(limit_bytes))
        return ["systemd-run", "--quiet", "--wait", "--pipe"] + props + ["--"] + cmd

    def _spawn(self, job: Dict[str, Any], limit_bytes: int):
        env = {k: v for k, v in os.environ.items() if k in ALLOWED_ENV}
        env["NUXEL_LLAMA_LIB"] = self.lib_path
        env["LD_LIBRARY_PATH"] = os.path.dirname(self.lib_path)
        payload = json.dumps(job, separators=(",", ":"), ensure_ascii=False) + "\n"
        if len(payload.encode()) >= 131072 or len(job.get("prompt", "").encode()) >= 65536:
            raise RuntimeError_("worker_input_limit")
        proc = subprocess.Popen(self._base_cmd(limit_bytes), stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env=env, text=True, encoding="utf-8", errors="replace", bufsize=1)
        assert proc.stdin is not None
        def feed():
            # Start the watchdog even if a worker never reads its input.
            try:
                with proc.stdin:
                    proc.stdin.write(payload)
            except BrokenPipeError:
                pass
        # Drain libllama diagnostics so a full stderr pipe cannot stall generation.
        proc.penguru_diagnostics = deque(maxlen=16)
        def drain():
            with proc.stderr:
                for chunk in iter(lambda: proc.stderr.read(4096), ""):
                    proc.penguru_diagnostics.append(chunk)
        try:
            threading.Thread(target=drain, daemon=True).start()
            threading.Thread(target=feed, daemon=True).start()
        except RuntimeError:
            proc.kill()
            proc.wait()
            raise
        return proc

    def _events(self, proc: subprocess.Popen) -> Iterator[Dict[str, Any]]:
        assert proc.stdout is not None
        expired = threading.Event()
        def expire():
            expired.set()
            if proc.poll() is None:
                proc.kill()
        watchdog = threading.Timer(180, expire)
        watchdog.daemon = True
        watchdog.start()
        try:
            yield from self._read_events(proc)
            if expired.is_set():
                yield {"event": "error", "code": "worker_timeout", "detail": "180 second worker deadline exceeded"}
        finally:
            watchdog.cancel()
            try:
                if proc.poll() is None:
                    proc.kill()
                proc.wait(timeout=5)
            finally:
                proc.stdout.close()


    def _read_events(self, proc: subprocess.Popen) -> Iterator[Dict[str, Any]]:
        for line in iter(lambda: proc.stdout.readline(262145), ""):
            if len(line) > 262144:
                yield {"event": "error", "code": "worker_protocol_error"}
                return
            line = line.strip()
            if not line:
                continue
            try:
                doc = json.loads(line)
            except (ValueError, RecursionError):
                yield {"event": "error", "code": "worker_protocol_error",
                       "detail": "Worker emitted an invalid JSON event"}
                return
            if (not isinstance(doc, dict) or not isinstance(doc.get("event"), str)
                    or (doc["event"] == "token" and not isinstance(doc.get("text"), str))):
                yield {"event": "error", "code": "worker_protocol_error"}
                return
            yield doc
        returncode = proc.wait()
        if returncode:
            yield {"event": "error", "code": "worker_exit",
                   "detail": "Worker exited with status %d" % returncode}

    def _run_job(self, job: Dict[str, Any], limit_bytes: int) -> Iterator[Dict[str, Any]]:
        with self._lock:
            self._request_id = job.pop("request_id", None)
            self._proc = self._spawn(job, limit_bytes)
            self._generating = True
            self._cancelled = False
            self._last_status = None
        try:
            for doc in self._events(self._proc):
                if self._cancelled:
                    if doc.get("event") == "token":
                        continue
                    if doc.get("event") in ("error", "oom"):
                        yield {"event": "cancelled"}
                        return
                yield doc
        finally:
            with self._lock:
                self._request_id = None
                self._generating = False
                if self._proc:
                    self._last_status = self._proc.poll()
                    if self._last_status is None:
                        self._proc.terminate()
                self._proc = None

    def load(self, manifest: Dict[str, Any], package_dir: str,
             profile: RuntimeProfile) -> Dict[str, Any]:
        start = time.monotonic()
        job = {"schema_version": 1, "op": "load_test",
               "model": manifest.get("model_id", "unknown"),
               "package_dir": package_dir,
               "options": {"threads": profile.threads,
                           "context": profile.context_limit}}
        self._loaded = None
        if not (1 <= profile.threads <= 16 and 256 <= profile.context_limit <= 32768):
            raise RuntimeError_("invalid_runtime_profile")
        weights = sum(f["size_bytes"] for f in manifest.get("files", []))
        if profile.memory_budget_bytes and weights > profile.memory_budget_bytes:
            raise RuntimeError_("insufficient_memory", "Model files exceed the worker memory budget")
        result = done = None
        for doc in self._run_job(job, profile.memory_budget_bytes):
            if doc["event"] == "loaded":
                result = doc
            elif doc["event"] == "done":
                done = doc
            elif doc["event"] in ("error", "oom"):
                raise RuntimeError_(doc.get("code") or "load_failed",
                                    doc.get("detail") or "")
        if (not result or not done or not isinstance(done.get("result"), str)
                or done.get("result") != "pass"
                or done.get("op") != job["op"]
                or done.get("architecture") != manifest.get("architecture")
                or result.get("architecture") != manifest.get("architecture")
                or (self._last_status not in (None, 0))):
            raise RuntimeError_("load_failed", "Missing or incompatible model load result")
        self._loaded = {"manifest": manifest, "package_dir": package_dir, "profile": profile,
                        "info": result, "load_ms": done.get("load_ms"), "at": time.time()}
        self._last = done
        return {"ok": True, "info": result, "done": done,
                "load_ms": int((time.monotonic() - start) * 1000)}

    def _generation_events(self, job, manifest, budget):
        """Validate a streaming response; success requires an exited, zero-status worker."""
        loaded = terminal = None
        count = length = 0
        nonempty = unloaded = False
        failure = {"event": "error", "code": "worker_protocol_error"}
        limit = job["options"]["max_tokens"]
        if type(limit) is not int or not 1 <= limit <= 2048:
            yield {"event": "error", "code": "invalid_token_limit"}
            return
        for doc in self._run_job(job, budget):
            kind = doc["event"]
            if kind in ("error", "oom") and doc.get("code") in (
                    "worker_exit", "worker_timeout", "worker_protocol_error"):
                terminal = doc
                continue
            if terminal is not None:
                if kind == "unloaded" and not unloaded:
                    unloaded = True
                    continue
                terminal = failure
                break
            if kind in ("error", "oom", "cancelled", "done"):
                terminal = doc
            elif kind == "loading" and loaded is None:
                continue
            elif kind == "loaded" and loaded is None and doc.get("architecture") == manifest.get("architecture"):
                loaded = doc
                yield doc
            elif kind == "token" and loaded and isinstance(doc.get("text"), str):
                count += 1
                length += len(doc["text"])
                nonempty |= bool(doc["text"].strip())
                if count > limit or length > 65536:
                    terminal = failure
                    break
                yield doc
            else:
                terminal = failure
                break
        if self._cancelled:
            yield {"event": "cancelled"}
        elif not terminal:
            yield {"event": "error", "code": "missing_terminal"}
        elif terminal.get("event") == "done":
            status = self._proc.poll() if self._proc is not None else self._last_status
            if status is None and self._proc is not None:
                try:
                    status = self._proc.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    yield {"event": "error", "code": "worker_no_exit"}
                    return
            if status not in (0, None) or (self._proc is None and self._last_status not in (0, None)):
                yield {"event": "error", "code": "worker_exit",
                       "detail": "Worker exited with status %s" % status}
                return
            if (not loaded or not nonempty
                    or type(terminal.get("generated_tokens")) is not int
                    or terminal["generated_tokens"] != count
                    or terminal.get("result") != "ok"):
                yield {"event": "error", "code": "invalid_generation"}
                return
            yield terminal
        elif terminal["event"] == "error" and terminal.get("code") == "worker_protocol_error":
            yield self._classified_worker_error(terminal)
        else:
            yield terminal

    def _classified_worker_error(self, fallback: Dict[str, Any]) -> Dict[str, Any]:
        """Classify an abnormal stream end without weakening the terminal contract."""
        code = fallback.get("code", "worker_protocol_error")
        detail = fallback.get("detail", "")
        if self._cancelled:
            return {"event": "cancelled"}
        if self._proc is not None:
            status = self._proc.poll()
            if status is not None and status != 0:
                return {"event": "error", "code": "worker_exit",
                        "detail": "Worker exited with status %d" % status}
            if status is None:
                return {"event": "error", "code": "worker_closed",
                        "detail": "Worker closed its event stream without a terminal event"}
        return {"event": "error", "code": code, "detail": detail}

    def generate(self, prompt: str, options: GenerationOptions,
                 memory_budget_bytes: int = 0) -> Iterator[InferenceEvent]:
        if not self._loaded:
            yield InferenceEvent("error", {"code": "not_loaded"})
            return
        m = self._loaded["manifest"]
        job = {"schema_version": 1, "op": "generate",
               "model": m.get("model_id"),
               "chat_template": m.get("runtime", {}).get("chat_template", ""),
               "package_dir": self._loaded["package_dir"],
               "prompt": prompt,
               "options": {"threads": self._loaded["profile"].threads,
                           "context": self._loaded["profile"].context_limit,
                           "max_tokens": options.max_tokens}}
        yield InferenceEvent("loading", {"engine": self.engine, "warm": True})
        job["request_id"] = options.request_id
        for doc in self._generation_events(job, m, memory_budget_bytes):
            ev = doc["event"]
            if ev == "token":
                yield InferenceEvent("token", {"text": doc.get("text", "")})
            elif ev == "done":
                self._last = doc
                yield InferenceEvent("done", doc)
            elif ev in ("error", "oom", "cancelled"):
                yield InferenceEvent(ev, doc)
            elif ev == "loaded":
                yield InferenceEvent("loaded", doc)

    def self_test(self, manifest: Dict[str, Any], package_dir: str,
                  profile: RuntimeProfile, prompt: str = "Reply with the word READY.",
                  max_tokens: int = 16) -> Dict[str, Any]:
        job = {"schema_version": 1, "op": "self_test",
               "model": manifest.get("model_id"),
               "chat_template": manifest.get("runtime", {}).get("chat_template", ""),
               "package_dir": package_dir, "prompt": prompt,
               "options": {"threads": profile.threads,
                           "context": profile.context_limit,
                           "max_tokens": max_tokens}}
        loaded, done, output = None, None, []
        for doc in self._generation_events(job, manifest, profile.memory_budget_bytes):
            if doc["event"] == "loaded":
                loaded = doc
            elif doc["event"] == "token":
                output.append(doc.get("text", ""))
            elif doc["event"] == "done":
                done = doc
            elif doc["event"] in ("error", "oom"):
                return {"result": "fail", "code": doc.get("code"),
                        "detail": doc.get("detail"), "loaded": loaded}
        if not done:
            return {"result": "fail", "code": "no_done_event", "loaded": loaded}
        count = done.get("generated_tokens")
        if (not loaded or loaded.get("architecture") != manifest.get("architecture")
                or type(count) is not int or not 1 <= count <= max_tokens or not "".join(output).strip()):
            return {"result": "fail", "code": "invalid_generation", "loaded": loaded}
        return {"result": "pass", "loaded": loaded, "done": done,
                "output": "".join(output)[:2000]}

    def cancel(self, request_id: str) -> Dict[str, Any]:
        with self._lock:
            if self._request_id and self._request_id != request_id:
                return {"ok": False, "detail": "different request"}
            self._cancelled = True
            if self._proc and self._proc.poll() is None:
                try:
                    self._proc.send_signal(signal.SIGTERM)
                except OSError:
                    pass
                return {"ok": True, "request_id": request_id, "signal": "SIGTERM"}
        return {"ok": False, "request_id": request_id, "detail": "no active job"}

    def health(self) -> Dict[str, Any]:
        return {"ok": self._loaded is not None and not self._generating,
                "loaded": self._loaded is not None,
                "generating": self._generating,
                "pid": self._proc.pid if self._proc else None}

    def unload(self, reason: str) -> Dict[str, Any]:
        with self._lock:
            if self._proc and self._proc.poll() is None:
                self._proc.send_signal(signal.SIGTERM)
            self._loaded = None
        return {"ok": True, "reason": reason}

    def info(self) -> Dict[str, Any]:
        loaded = self._loaded or {}
        info = loaded.get("info") or {}
        return {"engine": self.engine, "package_format": self.package_format,
                "provider": "CPU", "lib_path": self.lib_path,
                "loaded": bool(self._loaded),
                "architecture": info.get("architecture"),
                "n_params": info.get("n_params"),
                "load_ms": loaded.get("load_ms")}


def options_threads(manifest: Dict[str, Any]) -> int:
    return int(os.environ.get("NUXEL_PENGURU_THREADS", "4"))
