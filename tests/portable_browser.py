"""Portable UI with deterministic local recognition and playback events."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
    page = browser.new_page()
    page.set_default_timeout(4000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.add_init_script("""
        class Local {
          get processLocally(){return this.local}
          set processLocally(value){this.local=value}
          start(){if(!this.local) throw Error('cloud'); window.mic=this}
          abort(){window.mic=null}
        }
        window.SpeechRecognition=Local
        window.emit=text=>{let m=mic;window.mic=null;m.onresult({results:[[{transcript:text}]]});m.onend()}
        Object.defineProperty(window,'speechSynthesis',{value:{
          getVoices:()=>[{localService:true,lang:'en-US'}],speak:u=>window.playing=u,cancel:()=>{}
        }})
        window.SpeechSynthesisUtterance=class {constructor(text){this.text=text}}
    """)
    page.goto(Path('dist/portable.html').resolve().as_uri())
    page.get_by_text('Model library · verified GGUF').click()
    page.click('#bulk')
    expect(page.locator('#confirm')).to_be_disabled()
    expect(page.locator('#terms')).to_contain_text('ChatBird')
    expect(page.locator('#terms')).to_contain_text('CodeBird')
    page.check('#agree')
    expect(page.locator('#confirm')).to_be_enabled()
    page.get_by_role('button',name='Back',exact=True).click()
    page.click('#listen')
    def utter(text):
        page.wait_for_function('!!window.mic')
        page.evaluate('t=>emit(t)',text)
    utter('hello without wake')
    utter('[music]')
    utter('Hey PenGuru chat bird hello')
    expect(page.locator('#prompt')).to_have_value('hello')
    expect(page.locator('#history article')).to_have_count(0)
    page.click('#clear')
    page.check('#handsfree')
    page.check('#talk')
    page.click('#listen')
    utter('PenGuru code bird sort in Python')
    expect(page.locator('#history article').last).to_contain_text('CodeBird')
    assert page.evaluate('!!playing && !mic')
    page.evaluate('playing.onend()')
    utter('hello')
    utter('PenGuru chat who are you')
    expect(page.locator('#history article')).to_have_count(4)
    expect(page.locator('#history article').last).to_contain_text('NUXAI')
    page.evaluate('playing.onend()')
    utter('PenGuru stop')
    expect(page.locator('#listen')).to_have_text('Listen')
    with page.expect_download() as download:
        page.click('#export')
    assert 'NUXAI' in download.value.path().read_text()
    assert not errors, errors
    browser.close()
    print('Portable wake, review, talkback, routing, stop and export PASS')
