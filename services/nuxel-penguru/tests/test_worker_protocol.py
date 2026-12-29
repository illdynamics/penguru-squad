from collections import deque
from pathlib import Path
import subprocess
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.llama_cpp.adapter import LlamaCppRuntime


from common.runtime_api import RuntimeProfile, RuntimeError_


class WorkerProtocolTests(unittest.TestCase):
    def events(self, script):
        process = subprocess.Popen([sys.executable, '-c', script], stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True)
        process.penguru_diagnostics = deque(maxlen=16)
        try:
            return list(LlamaCppRuntime(runner=False)._events(process))
        finally:
            process.stdout.close()

    def test_multiline_response_is_encoded_in_token_events(self):
        result = self.events('import json; print(json.dumps({"event":"token","text":"print(\\\"hello\\\")\\n"})); print(json.dumps({"event":"done","generated_tokens":1}))')
        self.assertEqual([item['event'] for item in result], ['token', 'done'])

    def test_malformed_output_fails_loudly(self):
        result = self.events('print(\'{"event":"done","output":"unescaped"quote"}\')')
        self.assertEqual(result[0]['code'], 'worker_protocol_error')

    def test_invalid_shapes_and_oversize(self):
        for script in ("print(42)", """print('{"event":"token","text":7}')""", "print('x'*300000)"):
            self.assertEqual(self.events(script)[0]["code"], "worker_protocol_error")

    def test_abnormal_exit_is_reported(self):
        result = self.events('raise SystemExit(7)')
        self.assertEqual(result[0]['code'], 'worker_exit')
        self.assertIn('status 7', result[0]['detail'])

    def test_self_test_requires_real_output(self):
        rt = LlamaCppRuntime(runner=False)
        profile = RuntimeProfile("llama.cpp", "GGUF")
        events = [{"event": "loaded", "architecture": "llama"},
                  {"event": "token", "text": "OK"},
                  {"event": "done", "generated_tokens": 1, "result": "ok"}]
        for stream, expected in [(events, "pass"), (events[1:], "fail"),
                                 (events[::2], "fail"), (events[:-1], "fail")]:
            with patch.object(rt, "_run_job", return_value=stream):
                result = rt.self_test({"architecture": "llama"}, "fixture", profile)
                self.assertEqual(result["result"], expected)

    def test_resource_limits_before_spawn(self):
        rt = LlamaCppRuntime(runner=False)
        for opts in (dict(threads=0), dict(context_limit=65536), dict(memory_budget_bytes=32)):
            with patch.object(rt, "_spawn") as spawn, self.assertRaises(RuntimeError_):
                rt.load({"files": [{"size_bytes": 64}]}, "fixture", RuntimeProfile("llama.cpp", "GGUF", **opts))
            spawn.assert_not_called()

    def test_late_crash_invalidates_load(self):
        rt = LlamaCppRuntime(runner=False)
        events = [{"event": "loaded", "architecture": "llama"},
                  {"event": "done", "op": "load_test", "result": "pass", "architecture": "llama"},
                  {"event": "error", "code": "worker_exit"}]
        with patch.object(rt, "_run_job", return_value=events), self.assertRaises(RuntimeError_):
            rt.load({"architecture": "llama"}, "fixture", RuntimeProfile("llama.cpp", "GGUF"))
        self.assertIsNone(rt._loaded)

    def test_protocol_error_after_done_is_not_a_success(self):
        rt = LlamaCppRuntime(runner=False)
        start = [{"event": "loaded", "architecture": "llama"}, {"event": "token", "text": "OK"}]
        done = {"event": "done", "generated_tokens": 1, "result": "ok"}
        bad = {"event": "error", "code": "worker_protocol_error"}
        with patch.object(rt, "_run_job", return_value=start + [done, bad]):
            events = list(rt._generation_events({"options": {"max_tokens": 4}},
                                                {"architecture": "llama"}, 0))
        self.assertEqual(events[-1]["event"], "error")
        self.assertEqual(events[-1]["code"], "worker_protocol_error")

    def test_generation_terminal_contract(self):
        rt = LlamaCppRuntime(runner=False)
        start = [{"event": "loaded", "architecture": "llama"}, {"event": "token", "text": "OK"}]
        done = {"event": "done", "generated_tokens": 1, "result": "ok"}
        for suffix, expected in [
            ([], "error"), ([done], "done"), ([done, done], "error"),
            ([done, start[1]], "error"), ([done, {"event":"error","code":"worker_exit"}], "error"),
            ([{"event":"oom"}], "oom"), ([dict(done, generated_tokens=True)], "error"),
            ([dict(done, generated_tokens=2)], "error"),
            ([dict(done, result="fail")], "error"), ([{"event":"cancelled"}], "cancelled")]:
            with self.subTest(suffix=suffix), patch.object(rt, "_run_job", return_value=start+suffix):
                events = list(rt._generation_events({"options":{"max_tokens":4}}, {"architecture":"llama"}, 0))
                self.assertEqual([e["event"] for e in events], ["loaded","token",expected])


    def test_duplicate_and_late_events_are_rejected(self):
        rt = LlamaCppRuntime(runner=False)
        loaded = {"event": "loaded", "architecture": "llama"}
        token = {"event": "token", "text": "OK"}
        done = {"event": "done", "generated_tokens": 1, "result": "ok"}
        cases = [
            ([loaded, loaded, token, done], "worker_protocol_error"),
            ([loaded, token, done, {"event": "token", "text": "late"}], "worker_protocol_error"),
            ([loaded, token, {"event": "done", "generated_tokens": 1, "result": "ok"}, {"event": "done"}], "worker_protocol_error"),
        ]
        for stream, expected in cases:
            with self.subTest(stream=stream), patch.object(rt, "_run_job", return_value=stream):
                events = list(rt._generation_events({"options": {"max_tokens": 4}},
                                                    {"architecture": "llama"}, 0))
                self.assertEqual(events[-1]["event"], "error")
                self.assertEqual(events[-1]["code"], expected)

    def test_worker_cancel_is_terminal_and_cleans_up(self):
        rt = LlamaCppRuntime(runner=False)
        job = {"options": {"max_tokens": 4}, "request_id": "race"}
        manifest = {"architecture": "llama"}
        proc = subprocess.Popen([
            sys.executable, "-c",
            "import json, time; print(json.dumps({\"event\":\"loaded\",\"architecture\":\"llama\"}), flush=True); time.sleep(5)"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        proc.penguru_diagnostics = deque(maxlen=16)
        with patch.object(rt, "_spawn", return_value=proc):
            stream = rt._run_job(job, 0)
            next(stream)
            self.assertTrue(rt.cancel("race")["ok"])
            self.assertEqual([doc["event"] for doc in stream], ["cancelled"])
        self.assertIsNotNone(proc.poll())
        self.assertIsNone(rt._proc)

    def test_generation_rejects_nonzero_worker_exit_after_done(self):
        rt = LlamaCppRuntime(runner=False)
        class Finished:
            def poll(self):
                return 7
        rt._proc = Finished()
        stream = [
            {"event": "loaded", "architecture": "llama"},
            {"event": "token", "text": "OK"},
            {"event": "done", "generated_tokens": 1, "result": "ok"},
        ]
        with patch.object(rt, "_run_job", return_value=stream):
            events = list(rt._generation_events({"options": {"max_tokens": 4}},
                                                 {"architecture": "llama"}, 0))
        self.assertEqual(events[-1]["event"], "error")
        self.assertEqual(events[-1]["code"], "worker_exit")

    def test_load_rejects_late_nonzero_worker_exit(self):
        rt = LlamaCppRuntime(runner=False)
        stream = [
            {"event": "loaded", "architecture": "llama"},
            {"event": "done", "op": "load_test", "result": "pass", "architecture": "llama"},
        ]
        def run(job, budget):
            rt._last_status = 7
            yield from stream
        with patch.object(rt, "_run_job", run), self.assertRaises(RuntimeError_):
            rt.load({"architecture": "llama"}, "fixture", RuntimeProfile("llama.cpp", "GGUF"))
        self.assertIsNone(rt._loaded)

    def test_protocol_validates_done_op_and_result(self):
        rt = LlamaCppRuntime(runner=False)
        stream = [
            {"event": "loaded", "architecture": "llama"},
            {"event": "done", "op": "wrong", "result": "pass", "architecture": "llama"},
        ]
        with patch.object(rt, "_run_job", return_value=stream), self.assertRaises(RuntimeError_):
            rt.load({"architecture": "llama"}, "fixture", RuntimeProfile("llama.cpp", "GGUF"))
        self.assertIsNone(rt._loaded)

    def test_stalled_worker_is_killed(self):
        timer = threading.Timer
        with patch('runtime.llama_cpp.adapter.threading.Timer', side_effect=lambda delay, callback: timer(.1, callback)):
            result = self.events('import time; time.sleep(10)')
        self.assertEqual(result[-1]['code'], 'worker_timeout')


if __name__ == '__main__':
    unittest.main()
