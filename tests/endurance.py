"""Bounded lifecycle and simultaneous-request checks with no model or hardware."""
import concurrent.futures
import os
import socket
import resource
from pathlib import Path
import sys
import tempfile
import threading
import time
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
svc = root / 'services/nuxel-penguru'
sys.path[:0] = [str(svc), str(root / 'portable')]
cycles = int(os.getenv("PENGURU_CYCLES", "250"))
if not 1 <= cycles <= 20000:
    raise ValueError("PENGURU_CYCLES must be 1..20000")
start = time.monotonic()
with tempfile.TemporaryDirectory() as state:
    os.environ.update(NUXEL_PENGURU_STATE=state, NUXEL_PENGURU_MANIFESTS=str(svc / 'manifests'))
    from common.config import DEFAULTS
    from service import Controller
    from desktop import server
    controller = Controller(dict(DEFAULTS, enabled=True))
    identity = dict(app_id='org.nuxel.PenGuru', session_id='fixture')
    def send(_):
        return controller.submit(identity, dict(text='Clarify', route_override='ASK'))
    release = threading.Event()
    real = controller._handle
    def held(*args):
        assert release.wait(5)
        return real(*args)
    with patch.object(controller, '_handle', held), concurrent.futures.ThreadPoolExecutor(12) as pool:
        try:
            responses = list(pool.map(send, range(32), timeout=5))
            assert sum(r['ok'] for r in responses) == 1
            assert sum(r.get('error') == 'busy' for r in responses) == 31
        finally:
            release.set()
    def idle():
        assert controller._generation_lock.acquire(timeout=3)
        controller._generation_lock.release()
    idle()
    try:
        import psutil
        process = psutil.Process()
    except ImportError:
        process = None
    def descriptors():
        if process and hasattr(process, 'num_fds'):
            return process.num_fds()
        return len(os.listdir('/proc/self/fd')) if os.path.isdir('/proc/self/fd') else None
    def snapshot():
        return dict(fds=descriptors(), children=len(process.children()) if process else None, threads=threading.active_count(),
                    peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    storage=sum(p.stat().st_size for p in Path(state).rglob('*') if p.is_file()),
                    pending=controller.queue.pending_count())
    # HTTPServer resolves its host. Darwin retains one resolver socket per process.
    socket.getfqdn('127.0.0.1')
    baseline = snapshot()
    before = descriptors()
    with server(root / 'dist/portable.html') as local:
        local.request_queue_size = 24
        loop = threading.Thread(target=local.serve_forever, args=(.02,))
        loop.start()
        clients = []
        try:
            for i in range(12):
                sock = socket.create_connection(local.server_address, timeout=3)
                sock.sendall(b"GET / HTTP/1.1\r\n")
                clients.append(sock)
            with socket.create_connection(local.server_address, timeout=3) as extra:
                assert extra.recv(1) == b""
        finally:
            for sock in clients:
                sock.close()
            local.shutdown()
            loop.join(2)
    for i in range(100):
        if threading.active_count() <= baseline["threads"]:
            break
        time.sleep(.01)
    crashes = cancels = 0
    for i in range(cycles):
        if time.monotonic() - start > max(45, cycles * .20):
            raise TimeoutError(f'deadline after {i} requests')
        if i % 25 == 0:
            with patch.object(controller, "_handle", side_effect=RuntimeError("fixture")):
                failed = send(i)
                idle()
                assert controller.queue.get(failed["request_id"])["status"] == "error"
                crashes += 1
            release.clear()
            with patch.object(controller, "_handle", held):
                pending = send(i)["request_id"]
                assert controller.queue.request_cancel(pending, identity["app_id"], identity["session_id"])
                release.set()
                idle()
                assert controller.queue.get(pending)["status"] == "cancelled"
                cancels += 1
        response = send(i)
        idle()
        assert controller.queue.get(response['request_id'])['status'] == 'awaiting_user'
        with server(root / 'dist/portable.html') as local:
            assert local.server_address[0] == '127.0.0.1'
    assert controller.queue.pending_count() == 0
    after = descriptors()
    assert before == after, (before, after)
    print('before', baseline, 'after', snapshot(), 'exceptions', crashes, 'cancellations', cancels)
    print(f'32 concurrent submissions, {cycles} ASK requests and server cycles in {time.monotonic()-start:.3f}s, descriptors {before} -> {after}')
