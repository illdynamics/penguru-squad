import {mountBeak} from '../settings/penguru-beak.js';
import {voiceControls, modeLabel} from './voice.js';
import {bridge} from '../../nuxel-common/bridge.js';
import {modelLibrary} from './model-library.js';
import {talkbackControls} from './talkback.js';

const $ = id => document.getElementById(id);
let enabled = false, request = null, lastOutput = '', currentReply = null;
let spokenRequest = '';
const beak = mountBeak($('beak'), call);
const library = modelLibrary($('cards'), call);
const voice = voiceControls(call, () => enabled && !request, (text, auto, meta) =>
  autoSendText(text, Object.assign({auto}, meta || {})));
const talkback = talkbackControls(call);
window.addEventListener('penguru:transcript-ready', () => page('chat'));

// A voice command heard by the persistent SonarBird listener (for example
// "Penguru stop" or "Penguru cancel") controls the foreground conversation too.
window.__penguruVoiceCommand = command => {
  const value = String(command || '').toLowerCase();
  if (value === 'stop' || value === 'cancel') {
    voice.disarm(); talkback.stop(); voice.stop().catch(() => {});
    if (request) call('cancel', {request_id: request}).catch(() => {});
    notice(value === 'stop' ? 'Stopped by voice command.' : 'Cancelled by voice command.');
    page('chat');
    return true;
  }
  if (value === 'send') {
    const text = $('prompt').value.trim();
    if (text) sendMessage(text).catch(error => notice(error.message));
    return true;
  }
  return false;
};
async function call(op, params = {}) {
  let r;
  try {
    r = await bridge.call('penguru', op, params);
  } catch (error) {
    const text = String(error && error.message || error);
    if (text.includes('launcher_token_required')) {
      throw new Error('Launcher token required. Reopen PenGuru from the Nuxel launcher.');
    }
    if (error && error.status === 401) {
      throw new Error('The bridge rejected the launcher token (expired or revoked). Reopen PenGuru from the Nuxel launcher.');
    }
    throw error;
  }
  if (!r || r.ok !== true) throw new Error(r?.detail || r?.error || 'PenGuru is unavailable');
  return r;
}

function notice(text) { $('notice').textContent = text; }
function page(name) {
  if (name === 'settings' && enabled) beak.refresh();
  for (const id of ['chat','models','settings','diagnostics']) $(id).hidden = id !== name;
  document.querySelectorAll('[data-page]').forEach(b => b.setAttribute('aria-current', String(b.dataset.page === name)));
}
document.querySelectorAll('[data-page]').forEach(b => b.onclick = () => page(b.dataset.page));

function message(role, text) {
  const el = document.createElement('article'); el.className = 'message ' + role;
  const meta = document.createElement('div'); meta.className = 'meta'; meta.textContent = role === 'user' ? 'You' : 'PenGuru';
  const pre = document.createElement('pre'); pre.textContent = text; el.append(meta, pre); $('messages').append(el);
  try { el.scrollIntoView({block: 'end', behavior: 'smooth'}); } catch (error) { /* older WebView */ }
  return {meta, pre};
}

// Voice transcripts and background wake-word commands are sent immediately.
// Nothing is left waiting in the textarea: the user asked for hands-free use.
const ASSISTANT_MODES = ['squad', 'chatbird', 'codebird'];

// A spoken "Penguru chat" / "Penguru code" forces the matching assistant mode.
async function applyMode(name) {
  const mode = ASSISTANT_MODES.includes(name) ? name : '';
  if (!mode) return '';
  if ($('mode')) $('mode').value = mode;
  try {
    await call('set_mode', {mode});
  } catch (error) {
    notice(error.message);
  }
  return mode;
}

async function sendMessage(rawText, options = {}) {
  const text = String(rawText || '').trim();
  if (!text || request) return false;
  if (!enabled) {
    try {
      await call('set_enabled', {enabled: true});
      await refresh();
    } catch (error) {
      notice(error.message);
      return false;
    }
  }
  if (!options.auto) voice.disarm();
  try { await voice.stop(); } catch (error) { /* already closed */ }
  $('prompt').value = text;
  page('chat');
  try {
    message('user', text);
    currentReply = message('assistant', 'Routing…');
    const override = Object.prototype.hasOwnProperty.call(options, 'routeOverride')
      ? options.routeOverride : ($('route').value || null);
    const r = await call('submit', {text, route_override: override});
    request = r.request_id;
    $('route').value = '';

    $('prompt').value = '';
    $('cancel').disabled = false;
    $('send').disabled = true;
    if (options.auto) {
      notice(options.heard ? `Heard “${options.heard}” · sent automatically` : 'Sent automatically');
    }
    return true;
  } catch (error) {
    notice(error.message);
    voice.disarm();
    if (currentReply) currentReply.pre.textContent = error.message;
    return false;
  }
}

let ready = false;
const queuedVoice = [];
async function autoSendText(text, meta = {}) {
  const value = String(text || '').trim();
  const mode = ASSISTANT_MODES.includes(meta.mode) ? meta.mode : '';
  if (!ready) { queuedVoice.push({value, meta}); return false; }
  if (mode) await applyMode(mode);
  if (!value) {
    if (mode) {
      notice(modeLabel(mode) + ' selected' + (meta.heard ? ' by voice' : '') + '.');
      page('chat');
      return true;
    }
    return false;
  }
  const options = Object.assign({auto: true}, meta);
  if (mode) {
    options.routeOverride = mode === 'codebird' ? 'CODE'
      : mode === 'chatbird' ? 'CHAT' : null;
  }
  return sendMessage(value, options);
}
async function refresh() {
  const r = await call('status'); const s = r.status;
  enabled = s.enabled;
  $('beak').hidden = !enabled;
  if (enabled && !$('settings').hidden) beak.refresh();
  $('voice-loop').disabled = !enabled;
  for (const id of ['mic','voice-talk','voice-wake','talkback-test']) $(id).disabled = !enabled;
  $('power').textContent = enabled ? 'Turn PenGuru off' : 'Enable PenGuru';
  $('send').disabled = !enabled || !!request; $('mode').disabled = $('runtime').disabled = !enabled;
  $('mode').value = s.mode || 'squad'; $('runtime').value = s.runtime_preference || 'auto';
  notice(enabled
    ? `${s.state} · ${s.engine || 'No model loaded'} · CPU · local only`
    : 'PenGuru is OFF. Enable it to manage models and start a conversation.');
  library.render(s.models || [], enabled, s.per_model_engine || {}, s);
}

$('power').onclick=async()=>{try{voice.disarm();talkback.stop();await voice.stop();await call('set_enabled',{enabled:!enabled});request=null;$('cancel').disabled=true;await refresh();}catch(e){notice(e.message);}};
$('mode').onchange=()=>applyMode($('mode').value).catch(e=>notice(e.message));
$('runtime').onchange=()=>call('set_runtime',{preference:$('runtime').value}).catch(e=>notice(e.message));
$('compose').onsubmit=e=>{e.preventDefault();sendMessage($('prompt').value).catch(err=>notice(err.message));};
$('cancel').onclick=()=>request&&call('cancel',{request_id:request}).catch(e=>notice(e.message));
$('clear').onclick=async()=>{try{voice.disarm();talkback.stop();await voice.stop();if(request)await call('cancel',{request_id:request});await call('clear_all');request=null;lastOutput='';$('messages').replaceChildren();$('cancel').disabled=true;$('send').disabled=!enabled;}catch(e){notice(e.message);}};
$('export').onclick=()=>{if(!lastOutput){notice('No response to export yet.');return;}const filename='penguru-response.txt';const host=window.NuxelAndroid;if(host&&typeof host.saveText==='function'){try{const saved=host.saveText(filename,lastOutput);notice(saved?'Response saved to '+saved:'Could not save the response.');return;}catch(e){notice('Could not save the response: '+e.message);return;}}const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([lastOutput],{type:'text/plain'}));a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);};
$('refresh').onclick=async()=>{try{$('details').textContent=JSON.stringify(await call('diagnostics'),null,2);}catch(e){notice(e.message);}};

let polling=false;
setInterval(async()=>{if(polling)return;polling=true;try{
  if(request){
    const owner=request;
    const r=(await call('get',{request_id:owner})).request;
    if (owner !== request) return;
    currentReply.meta.textContent=[r.route,r.reason_code,r.confidence!=null?Math.round(r.confidence*100)+'%':'',r.engine,r.variant_id,r.revision].filter(Boolean).join(' · ');
    lastOutput=r.output||'';
    currentReply.pre.textContent=r.output||r.error||(r.status==='awaiting_user'?'Please clarify, or choose CHAT or CODE and send again.':r.status);
    // Talkback reads each completed answer once, even if polling sees it again.
    let playback;
    if(r.status==='done'&&r.output&&spokenRequest!==owner){spokenRequest=owner;playback=talkback.speak(r.output);}
    if(['done','error','cancelled','awaiting_user'].includes(r.status)){request=null;$('cancel').disabled=true;$('send').disabled=!enabled;
      if (r.status==='done' || r.status==='awaiting_user') Promise.resolve(playback).then(()=>voice.rearm());
      else voice.disarm();
    }
  }
}catch(e){notice(e.message);}finally{polling=false;}},1000);
function syncTalkbackControls() {
  const enabledBox = $('talkback-toggle');
  const settingsBox = $('talkback-enabled');
  const on = talkback.state.enabled;
  if (enabledBox) enabledBox.checked = on;
  if (settingsBox) settingsBox.checked = on;

  $('talkback-status').textContent = talkback.status();
}
talkback.onChange(syncTalkbackControls);
for (const id of ['talkback-toggle', 'talkback-enabled']) {
  if ($(id)) $(id).onchange = () => talkback.setEnabled($(id).checked);
}
if ($('talkback-rate')) {
  $('talkback-rate').value = String(talkback.state.rate);
  $('talkback-rate').oninput = () => talkback.setRate($('talkback-rate').value);
}
if ($('talkback-pitch')) {
  $('talkback-pitch').value = String(talkback.state.pitch);
  $('talkback-pitch').oninput = () => talkback.setPitch($('talkback-pitch').value);
}
if ($('talkback-test')) {
  $('talkback-test').onclick = () => {
    if (!talkback.state.enabled) talkback.setEnabled(true);
    talkback.speak('PenGuru talkback is ready. This is what an answer sounds like.');
  };
}
if ($('talkback-stop')) $('talkback-stop').onclick = () => talkback.stop();

syncTalkbackControls();
setInterval(syncTalkbackControls, 1000);
page(location.hash==='#models'?'models':location.hash==='#settings'?'settings':'chat');
refresh().catch(e=>notice(e.message)).finally(() => {
  ready = true;
  for (const item of queuedVoice.splice(0)) autoSendText(item.value, item.meta);
});
