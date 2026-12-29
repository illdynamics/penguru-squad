"""Use Chromium and actual Nuxel handlers. Substitute only launcher transport and device I/O."""
import os, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
svc = root/'services/nuxel-penguru'
sys.path.insert(0,str(svc))
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    os.environ.update(NUXEL_PENGURU_STATE=tmp, NUXEL_PENGURU_MANIFESTS=str(svc/'manifests'),
                      NUXEL_PENGURU_MANIFEST_KEY=str(svc/'keys/owner-release-public.pem'))
    from service import Handler, Controller
    from common.config import DEFAULTS
    handler = object.__new__(Handler)
    handler.controller = Controller(dict(DEFAULTS,enabled=True))
    ident = dict(app_id='org.nuxel.PenGuru', session_id='integration-test')
    calls = []
    def rpc(op,params):
        calls.append(op)
        return handler._dispatch(ident,dict(params,op=op))
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'), args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream'])
    page=browser.new_page()
    page.set_default_timeout(6000)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.expose_function('rpc',rpc)
    def serve(route):
        path=route.request.url.split('http://localhost/')[-1].split('?')[0]
        if path=='pwa/nuxel-common/bridge.js':
            route.fulfill(content_type='application/javascript',body="""export const bridge={call:(ns,op,p)=>{if(ns!=='penguru')throw Error(ns);return window.rpc(op,p)}}""")
        elif path.startswith('pwa/') and root in (root/path).resolve().parents and (root/path).is_file():
            route.fulfill(path=root/path)
        else: route.abort()
    page.route('**/*',serve)
    page.goto('http://localhost/pwa/nuxel-apps/penguru/index.html')
    try:
        page.wait_for_function("document.querySelector('#power').textContent.includes('off')")
        page.click('[data-page=models]')
        assert 'ChatBird' in page.inner_text('#cards') and 'CodeBird' in page.inner_text('#cards')
        page.click('[data-page=chat]')
        page.select_option('#route','ASK')
        page.fill('#prompt','Clarify this request')
        page.click('#send')
        page.wait_for_function("document.querySelector('#messages').textContent.includes('Please clarify')")
        page.click('#clear')
        page.wait_for_function("document.querySelector('#messages').textContent===''")
        result=page.evaluate("""async()=>{const {parseVoiceText}=await import('./voice.js');return ['Penguru code sort this','Penguru chat hello','hello'].map(parseVoiceText)}""")
        assert [x['mode'] for x in result]==['codebird','chatbird',''],result
        assert result[0]['rest']=='sort this'
        page.click('#mic')
        page.wait_for_function("document.querySelector('#mic').getAttribute('aria-pressed')==='true'")
        page.wait_for_timeout(450)
        page.click('#mic')
        page.wait_for_timeout(550)
        assert 'transcribe' in calls
        page.click('[data-page=settings]')
        page.click('#talkback-test')
        page.wait_for_timeout(300)
        assert 'speak' in calls
        assert not errors,errors
        print('Chromium → Nuxel controller PASS',calls)
    finally:
        print(errors, page.inner_text('#notice'),page.inner_text('#mic-status'))
        browser.close()
