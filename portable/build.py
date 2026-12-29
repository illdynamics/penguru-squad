"""Bundle the APK's offline router and code examples for desktop and WebKit."""
import base64
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
apk=(root/'android/assets/public/pwa/nuxel-apps/penguru/local-engine.js').read_text()
def extract(name,next_name):
    return apk[apk.index('function '+name+'('):apk.index('function '+next_name+'(')].split('// PenGuru')[0]
router=extract('firstLine','identityReply')+extract('routeFor','reasonFor')+extract('codeReply','chatReply')
router+=(here/'responses.js').read_text()
icon=base64.b64encode((root/'pwa/nuxel-apps/penguru/icons/penguru-192.png').read_bytes()).decode()
out=root/'dist'
out.mkdir(exist_ok=True)
(out/'portable.html').write_text((here/'index.html').read_text().replace('ICON_DATA',icon).replace('/*ROUTER*/',router))
