// Added to the generated Android module after validating its recovered source.
function withGguf(engine, state, native) {
  const panel = document.getElementById('local-panel');
  if (!panel || !native) return engine;
  const section = document.createElement('section');
  section.innerHTML = '<h3>Offline replies</h3><select aria-label="On-device reply engine">' +
    '<option value="rules">Built-in rules</option><option value="small">SmolLM2 · both roles</option>' +
    '<option value="squad">ChatBird / CodeBird · GGUF</option></select>' +
    '<button type="button">Import verified GGUF</button><p class="hint"></p>';
  panel.prepend(section);
  const choice = section.querySelector('select');
  const label = section.querySelector('p');
  const pick = section.querySelector('button');
  if (!native.available()) {
    choice.disabled = pick.disabled = true;
    label.textContent = 'Local GGUF requires the bundled ARM64 worker.';
    return engine;
  }
  choice.value = localStorage.getItem('penguru-gguf') || 'rules';
  choice.onchange = () => localStorage.setItem('penguru-gguf', choice.value);
  pick.onclick = () => native.pick();
  const refresh = () => { label.textContent = native.details(); };
  refresh();
  setInterval(() => { if (!document.hidden && !panel.hidden) refresh(); }, 1500);
  let current = null;
  const original = engine.call;
  engine.call = async (op, params = {}) => {
    if (op === 'submit' && choice.value !== 'rules') {
      if (!state.enabled) return {ok:false, error:'disabled'};
      const route = params.route_override || routeFor(params.text, state.mode);
      if (route === 'CHAT' || route === 'CODE') {
        if (current?.status === 'generating') return {ok:false,error:'busy'};
        const id = 'gguf-' + Date.now().toString(36);
        const small = choice.value === 'small';
        const error = native.start(id, route, params.text, small);
        if (error) return {ok:false,error};
        current = {request_id:id, route, status:'generating', engine:'Android llama.cpp',
                   variant_id:small ? 'SmolLM2' : route === 'CODE' ? 'CodeBird' : 'ChatBird'};
        return {ok:true,request_id:id,status:'generating'};
      }
    }
    if (current && params.request_id === current.request_id) {
      if (op === 'get') {
        Object.assign(current, JSON.parse(native.poll(current.request_id)));
        return {ok:true,request:current};
      }
      if (op === 'cancel') {
        native.cancel(current.request_id);
        return {ok:true};
      }
    }
    if (current && (op === 'clear_all' || (op === 'set_enabled' && !params.enabled))) {
      native.cancel(current.request_id);
      current = null;
    }
    return original(op, params);
  };
  return engine;
}
