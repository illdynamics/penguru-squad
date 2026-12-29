"""Generate Android integration from the immutable recovered Java/web inputs."""
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
app = here.parent / "penguru-squad"
out = Path(sys.argv[1])
src = out / "integrated"
shutil.copytree(app / "src", src)
package = src / "org/nuxel/penguru"
shutil.copy(here / "LocalGguf.java", package)


def edit(file, before, after):
    text = file.read_text()
    if text.count(before) != 1:
        raise ValueError(f"{file} no longer has a unique integration point for {before!r}")
    file.write_text(text.replace(before, after))


main = package / "MainActivity.java"
edit(main, 'private WebView webView;', 'private WebView webView;\n    private LocalGguf gguf;')
edit(main, 'webView.addJavascriptInterface(new AndroidBridge(), "NuxelAndroid");',
     '''webView.addJavascriptInterface(new AndroidBridge(), "NuxelAndroid");
        gguf = new LocalGguf(this);
        webView.addJavascriptInterface(gguf, "PenGuruGguf");''')
edit(main, 'protected void onDestroy() {', '''protected void onDestroy() {
        if (gguf != null) gguf.close();''')
edit(main, 'super.onActivityResult(requestCode, resultCode, data);',
     '''super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == LocalGguf.PICK) {
            if (resultCode == RESULT_OK && data != null && gguf != null) gguf.install(data.getData());
            return;
        }''')
edit(main, 'getAssets().open("public/" + path)',
     '''getAssets().open(path.equals("pwa/nuxel-apps/penguru/local-engine.js")
                        ? "extensions/local-engine.js" : "public/" + path)''')
edit(main, 'request.grant(request.getResources());',
     'request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});')
edit(main, "pendingAudio.grant(pendingAudio.getResources());",
     "pendingAudio.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});")
extensions = out / "extra/extensions"
extensions.mkdir(parents=True)
module = extensions / "local-engine.js"
shutil.copy(here.parent / "assets/public/pwa/nuxel-apps/penguru/local-engine.js", module)
edit(module, 'return { call, runtimeCatalog, paths, status, cards };',
     'return withGguf({ call, runtimeCatalog, paths, status, cards }, state, window.PenGuruGguf);')
with module.open("a") as stream:
    stream.write("\n" + (here / "inference.js").read_text())

wake = package / "WakeWordService.java"
edit(wake, 'scheduleNext(5000L);\n            return;\n        }\n        if (forceWhisper',
     '''getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(PREF_ENABLED, false).apply();
            shutdown();
            stopSelf();
            return;
        }
        if (forceWhisper''')
boot = package / "BootReceiver.java"
edit(boot, 'Intent service = new Intent(context, WakeWordService.class)',
     '''if (Build.VERSION.SDK_INT >= 34) return; // Foreground activity must re-arm the microphone.
        Intent service = new Intent(context, WakeWordService.class)''')
tts = package / "TalkbackEngine.java"
edit(tts, 'private final Context context;', '''private final Context context;
    private android.media.AudioFocusRequest focus;
    private void releaseFocus() {
        if (focus != null) {
            context.getSystemService(android.media.AudioManager.class).abandonAudioFocusRequest(focus);
            focus = null;
        }
    }''')
edit(tts, 'String utteranceId = "penguru-" + System.currentTimeMillis();',
     '''releaseFocus();
            focus = new android.media.AudioFocusRequest.Builder(android.media.AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
                    .setOnAudioFocusChangeListener(change -> { if (change < 0) main.post(this::stop); }).build();
            if (context.getSystemService(android.media.AudioManager.class).requestAudioFocus(focus)
                    != android.media.AudioManager.AUDIOFOCUS_REQUEST_GRANTED) {
                updateState("error");
                return false;
            }
            String utteranceId = "penguru-" + System.currentTimeMillis();''')
edit(tts, 'private void updateState(String next) {',
     'private void updateState(String next) {\n        if (!"speaking".equals(next)) releaseFocus();')
edit(tts, 'synchronized void shutdown() {', 'synchronized void shutdown() {\n        releaseFocus();')
