"""Bundle shared on-device rules and voice policies into both portable clients."""
import base64
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
app = root/'pwa/nuxel-apps/penguru'
apk = root/'android/assets/public/pwa/nuxel-apps/penguru'

def read(path):
    return path.read_text(encoding='utf-8')

def section(path, start, end):
    src = read(path)
    pos = src.index(start)
    return src[pos:src.index(end, pos)].replace('export ', '')

engine = apk/'local-engine.js'
voice = app/'voice.js'
router = '\n'.join([
    section(engine, 'function choice(', 'export function identityReply('),
    section(engine, 'function identityQuestion(', 'function reasonFor('),
    section(engine, 'function codeReply(', 'function chatReply('),
    section(voice, 'const WAKE_WORD', 'const KEY_MODE'),
    section(voice, 'export function modeName(', 'export function voiceControls('),
    section(apk/'talkback.js', 'export function speakable(', 'export function talkbackControls('),
    read(here/'responses.js')
])
icon = base64.b64encode((app/'icons/penguru-192.png').read_bytes()).decode()
out = root/'dist'
out.mkdir(exist_ok=True)
page = (read(here/'index.html').replace('ICON_DATA', icon)
        .replace('APP_VERSION', read(root/'VERSION').strip())
        .replace('/*ROUTER*/', router).replace('/*LIBRARY*/', read(here/'library.js')).replace('/*VOICE*/', read(here/'voice.js')))
(out/'portable.html').write_text(page, encoding='utf-8')
