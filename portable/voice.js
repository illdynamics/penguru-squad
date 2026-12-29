// Only use on-device recognition. Never silently send speech to a network provider.
const nativeMic = window.webkit?.messageHandlers?.microphone;
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let listening = false, capture = null, playback = null, epoch = 0, retry;
function voiceStatus(text) { el('voiceStatus').textContent = text; }
function disarm(reason = 'Microphone off') {
  ++epoch;
  listening = false;
  clearTimeout(retry);
  const old = capture;
  capture = null;
  old?.abort();
  el('listen').textContent = 'Listen';
  el('listen').setAttribute('aria-pressed', 'false');
  voiceStatus(reason);
}
function resumeMic() {
  clearTimeout(retry);
  if (listening && !pending && !playback && !capture && !document.hidden)
    retry = setTimeout(listen, 350);
}
function receive(raw) {
  const clean = sanitizeTranscript(raw);
  if (STOP_RE.test(clean)) return stop();
  const turn = parseVoiceText(clean);
  if (!turn.hadWake) {
    voiceStatus('Waiting for “PenGuru”');
    return resumeMic();
  }
  if (turn.mode) el('mode').value = turn.mode;
  const text = sanitizeTranscript(turn.rest);
  if (!text || text.length > 8000 || SEND_RE.test(clean)) return resumeMic();
  if (el('prompt').value.trim()) return disarm('Send or clear your draft first.');
  el('prompt').value = text;
  if (!el('handsfree').checked) return disarm('Review the transcript and press Send.');
  voiceStatus('Microphone paused');
  document.querySelector('form').requestSubmit();
}
function listen() {
  if (!listening || capture || pending || playback || document.hidden) return;
  const ticket = ++epoch;
  const finish = (text, error) => {
    if (ticket !== epoch || !capture) return;
    capture = null;
    if (error) return disarm(error);
    receive(text);
  };
  voiceStatus('Listening · say “PenGuru” before each request');
  if (nativeMic) {
    capture = {abort: () => nativeMic.postMessage('stop').catch(()=>{})};
    nativeMic.postMessage('start').then(text => finish(text), e => finish('', String(e)));
    return;
  }
  try {
    if (!Recognition || !('processLocally' in Recognition.prototype))
      throw Error('On-device speech is unavailable here. Use typed input.');
    const mic = capture = new Recognition();
    mic.lang = 'en-US';
    mic.processLocally = true;
    mic.continuous = false;
    mic.interimResults = false;
    let transcript = '';
    mic.onresult = e => { transcript = e.results[0][0].transcript; };
    mic.onerror = e => {
      if (e.error !== 'no-speech') finish('', 'On-device speech stopped · '+e.error);
    };
    mic.onend = () => finish(transcript);
    mic.start();
  } catch (e) { disarm(e.message); }
}
el('listen').onclick = () => {
  if (listening) return disarm();
  if (pending || playback || el('prompt').value.trim()) return voiceStatus('Finish the current turn first.');
  listening = true;
  el('listen').textContent = 'Mute';
  el('listen').setAttribute('aria-pressed', 'true');
  listen();
};
function readAnswer(answer) {
  if (!el('talk').checked) return;
  const synth = window.speechSynthesis;
  const voice = synth?.getVoices().find(v => v.localService && v.lang.startsWith('en'));
  if (!voice) return message('Talkback', 'No local English voice is available.');
  const u = playback = new SpeechSynthesisUtterance(speakable(answer));
  u.voice = voice;
  u.rate = Number(el('rate').value);
  u.pitch = Number(el('pitch').value);
  u.onend = u.onerror = () => {
    if (playback !== u) return;
    playback = null;
    resumeMic();
  };
  synth.speak(u);
}
document.addEventListener('visibilitychange', () => { if (document.hidden) disarm(); });
window.addEventListener('pagehide', () => stop());
el('export').onclick = async () => {
  const text = Array.from(el('history').children, a => a.firstChild.textContent+'\n'+a.lastChild.textContent).join('\n\n');
  if (!text) return voiceStatus('There are no messages to export.');
  try {
    if (window.webkit?.messageHandlers?.shareText) return await window.webkit.messageHandlers.shareText.postMessage(text);
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([text], {type:'text/plain;charset=utf-8'}));
    link.download = 'PenGuru.txt';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  } catch (e) { voiceStatus(String(e)); }
};
