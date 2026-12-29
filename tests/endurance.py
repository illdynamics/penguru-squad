"""Bounded lifecycle and simultaneous-request checks with no model or hardware."""
import concurrent.futures
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
svc = root / 'services/nuxel-penguru'
sys.path[:0] = [str(svc), str(root / 'portable')]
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
    def descriptors():
        return len(os.listdir('/proc/self/fd')) if os.path.isdir('/proc/self/fd') else None
    before = descriptors()
    for i in range(250):
        if time.monotonic() - start > 30:
            raise TimeoutError(f'over 30 seconds after {i} requests')
        response = send(i)
        idle()
        assert controller.queue.get(response['request_id'])['status'] == 'awaiting_user'
        with server(root / 'dist/portable.html') as local:
            assert local.server_address[0] == '127.0.0.1'
    assert controller.queue.pending_count() == 0
    after = descriptors()
    assert before == after, (before, after)
    print(f'32 concurrent submissions, 250 ASK requests and server cycles in {time.monotonic()-start:.3f}s, descriptors {before} -> {after}')
