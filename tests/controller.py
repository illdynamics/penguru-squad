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
