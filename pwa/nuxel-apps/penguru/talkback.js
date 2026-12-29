const KEY_ENABLED = 'penguru-talkback-enabled';
const KEY_RATE = 'penguru-talkback-rate';
const KEY_PITCH = 'penguru-talkback-pitch';
const KEY_ENGINE = 'penguru-talkback-engine';

function read(key, fallback) {
  try {
    const value = localStorage.getItem(key);
    return value == null ? fallback : value;
  } catch (error) {
    return fallback;
  }
}

function write(key, value) {
  try {
    if (value == null || value === '') localStorage.removeItem(key);
    else localStorage.setItem(key, String(value));
  } catch (error) {
    /* storage unavailable */
  }
}

function number(value, fallback) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

/** Turn an assistant answer into something worth hearing. Code fences are
 *  skipped instead of read character by character; long answers are trimmed. */
export function speakable(text) {
  let value = String(text == null ? '' : text);
  value = value.replace(/```[\s\S]*?```/g, ' Code block omitted. ');
  value = value.replace(/`([^`]*)`/g, '$1');
  value = value.replace(/!\[[^\]]*\]\([^)]*\)/g, ' ');
  value = value.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1');
  value = value.replace(/https?:\/\/\S+/g, ' link ');
  // Do not make Android TTS read decorative separators out loud ("middle dot",
  // "bullet"). This is especially important for the answer header
  // "PenGuru · on-device": it should sound like "PenGuru on-device".
  value = value.replace(/\bPenGuru\s*[·•]\s*on-device\b/gi, 'PenGuru on-device');
  value = value.replace(/[·•]/g, ' ');
  value = value.replace(/[→←↑↓]/g, ' ');
  value = value.replace(/[#*_>~|]/g, ' ');
  value = value.replace(/\s+/g, ' ').trim();
  if (!value) value = 'The response is on screen.';
  return value.length > 1800 ? value.slice(0, 1799) + '…' : value;
}

// Use the same offline Piper policy and voice as Nuxel Settings.
export function talkbackControls(call) {
  const state = {enabled: read(KEY_ENABLED, '0') === '1', rate: number(read(KEY_RATE, '1'), 1)};
  let epoch = 0, player, finish, listener = () => {}, label = 'Local Piper · idle';
  function stop() {
    epoch++;
    if (player) player.pause();
    if (finish) finish();
    player = finish = null;
    label = 'Local Piper · idle';
    listener();
  }
  async function speak(text) {
    if (!state.enabled) return;
    stop();
    const id = epoch;
    try {
      // Keep individual WAV responses within the bridge's 1 MiB IPC frame.
      for (const chunk of speakable(text).match(/.{1,96}(?:\s|$)|.{1,96}/gu) || []) {
        label = 'Preparing local speech…';
        const result = await call('speak', {text: chunk});
        if (id !== epoch) return;
        player = new Audio('data:audio/wav;base64,' + result.audio_base64);
        player.playbackRate = state.rate;
        label = 'Speaking · Piper';
        await new Promise((resolve, reject) => {
          finish = player.onended = resolve;
          player.onerror = () => reject(Error('Cannot play Piper audio'));
          player.play().catch(reject);
        });
        if (id !== epoch) return;
      }
      stop();
    } catch (e) { if (id === epoch) { stop(); label = e.message; listener(); } }
  }
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  return {state, stop, speak, status: () => label, onChange(fn) { listener = fn; },
    setEnabled(on) { state.enabled = on; write(KEY_ENABLED, on ? '1' : '0'); if (!on) stop(); listener(); },
    setRate(rate) { state.rate = number(rate, 1); write(KEY_RATE, String(state.rate)); if (player) player.playbackRate = state.rate; }
  };
}
