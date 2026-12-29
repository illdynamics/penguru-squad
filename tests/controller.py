from pathlib import Path
import tempfile, os, sys, time
svc = Path(__file__).resolve().parents[1]/'services/nuxel-penguru'
sys.path.insert(0,str(svc))
with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(NUXEL_PENGURU_STATE=tmp, NUXEL_PENGURU_MANIFESTS=str(svc/'manifests'),
                      NUXEL_PENGURU_MANIFEST_KEY=str(svc/'keys/owner-release-public.pem'))
    from service import Handler, Controller
    from common.config import DEFAULTS
    handler = object.__new__(Handler)
    handler.controller = Controller(dict(DEFAULTS,enabled=True))
    def rpc(op, session='integration-test', **params):
        return handler._dispatch(dict(app_id='org.nuxel.PenGuru', session_id=session),dict(params,op=op))
    cards = rpc('status')['status']['models']
    print([(card['model_id'],[(v['status'],v['download_allowed']) for v in card['variants']]) for card in cards])
    assert {'chatbird','codebird','sonarbird'} <= {c['model_id'] for c in cards}
    assert rpc('set_mode',mode='squad')['ok']
    rid=rpc('submit',text='Clarify this request',route_override='ASK')['request_id']
    assert rpc('get',session='another',request_id=rid)['error']=='not_owner'
    for i in range(100):
        r=rpc('get',request_id=rid)['request']
        if r['status']=='awaiting_user':break
        time.sleep(.025)
    assert r['status']=='awaiting_user',r
    assert rpc('clear_all')['ok']
    assert not rpc('get',request_id=rid)['ok']
    print('Controller integration PASS')

    from unittest.mock import patch
    queue = handler.controller.queue
    with patch.object(queue, 'submit', side_effect=OSError('full')):
        assert rpc('submit', text='test')['error'] == 'queue_unavailable'
    assert not handler.controller._generation_lock.locked()
    with patch('service.threading.Thread.start', side_effect=RuntimeError):
        assert rpc('submit', text='test')['error'] == 'worker_unavailable'
    assert not handler.controller._generation_lock.locked()
    def enqueue(session):
        return queue.submit('org.nuxel.PenGuru', session, 'squad', 'auto', 'private')['request_id']
    old = enqueue('integration-test')
    other = enqueue('other')
    queue.update(other, output='retained')
    with patch.object(handler.controller.scheduler, 'cancel_active') as signal:
        handler.controller.scheduler.active_request = other
        assert rpc('cancel',request_id=old)['ok']
        queue.update(old, status='done')
        assert queue.get(old)['status'] == 'cancelled'
        assert rpc('cancel',request_id=old)['error'] == 'not_active'
        signal.assert_not_called()
    rpc('clear_all')
    assert queue.get(other)['output'] == 'retained'
    queue.recover_interrupted()
    assert queue.get(other)['error'] == 'service_interrupted'
    assert queue.pending_count() == 0
    print('Queue failure recovery, cancellation and session isolation PASS')
