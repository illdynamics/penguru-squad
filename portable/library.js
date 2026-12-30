const sizes = {small:105454432, ChatBird:2778282752, CodeBird:2783446304};
const picker = el('ggufFile');
let importing = false;
el('import').onclick = async () => {
  if (importing || pending) return;
  const slot = el('slot').value;
  if (!apple) { picker.value = ''; picker.click(); return; }
  importing = true;
  try {
    await window.webkit.messageHandlers.importModel.postMessage(slot);
    el('modelStatus').textContent = slot+' verified and installed.';
  } catch (e) { el('modelStatus').textContent = String(e); }
  finally { importing = false; }
};
picker.onchange = async () => {
  const file = picker.files[0], slot = el('slot').value;
  if (!file || importing || pending) return;
  if (file.size !== sizes[slot]) {
    el('modelStatus').textContent = 'Wrong file size. Expected '+sizes[slot]+' bytes.';
    return;
  }
  importing = true;
  el('modelStatus').textContent = 'Verifying '+slot+'…';
  try {
    const response = await fetch('import/'+slot, {method:'POST',
       headers:{'Content-Type':'application/octet-stream'},body:file});
    if (!response.ok) throw Error('Check the model revision, free space and runtime status.');
    el('modelStatus').textContent = slot+' verified and installed.';
  } catch (e) { el('modelStatus').textContent = String(e); }
  finally { importing = false; }
};

const downloads = /*CATALOG*/;
let batch = null;
const downloadStatus = el('modelStatus');
function cancelBatch(){
  if (!batch) return;
  batch.controller.abort();
  if (apple) window.webkit.messageHandlers.cancel.postMessage('stop').catch(()=>{});
  else fetch('cancel',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({ticket:batch.ticket})}).catch(()=>{});
}
el('cancelDownload').onclick = cancelBatch;
window.addEventListener('pagehide',cancelBatch);
function review(keys){
  const total = keys.reduce((n,k)=>n+sizes[k],0);
  el('terms').textContent = keys.map(k=>[k,downloads[k].source,downloads[k].notice].join('\n')).join('\n\n');
  el('total').textContent = 'Download '+total.toLocaleString()+' bytes from Hugging Face? Mobile data charges may apply. Existing verified copies are replaced after verification.';
  el('agree').checked = false;
  el('confirm').disabled = true;
  el('agree').onchange = () => {el('confirm').disabled = !el('agree').checked;};
  el('confirm').onclick = () => {
    if (!el('agree').checked || batch || importing || pending) return;
    el('review').close();
    transfer(keys);
  };
  el('review').showModal();
}
el('download').onclick = () => review([el('slot').value]);
el('bulk').onclick = () => review(Object.keys(downloads));
async function transfer(keys){
  const ticket = Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-');
  const controller = new AbortController();
  batch = {ticket, controller};
  disarm();
  el('cancelDownload').hidden = false;
  for(const id of ['download','bulk','import','listen','send'])el(id).disabled=true;
  try {
    for(const [index,slot] of keys.entries()){
      if(controller.signal.aborted)break;
      downloadStatus.textContent = 'Downloading and verifying '+slot+' ('+(index+1)+'/'+keys.length+')…';
      const params = {slot,revision:downloads[slot].source.split('/')[3],accepted:true,ticket};
      if(apple)await window.webkit.messageHandlers.downloadModel.postMessage(params);
      else {
        const response = await fetch('download',{method:'POST',headers:{'Content-Type':'application/json'},
          signal:controller.signal,body:JSON.stringify(params)});
        if(!response.ok)throw Error('Could not verify '+slot+'. Check the network and available storage.');
      }
    }
    downloadStatus.textContent = controller.signal.aborted ? 'Download cancelled.' : 'Verified and installed '+keys.join(', ')+'.';
  }catch(e){downloadStatus.textContent = controller.signal.aborted?'Download cancelled.':String(e);}
  finally{
    batch=null;
    el('cancelDownload').hidden=true;
    for(const id of ['download','bulk','import','listen','send'])el(id).disabled=false;
  }
}

if (apple) {
  const handlers = window.webkit.messageHandlers;
  const remove = el('removeModel');
  remove.hidden = !handlers.removeModel;
  remove.onclick = async () => {
    if (importing || batch || pending) return;
    const slot = el('slot').value;
    importing = true;
    try {
      if (await handlers.removeModel.postMessage(slot)) downloadStatus.textContent = slot+' removed.';
    } catch (e) { downloadStatus.textContent = String(e); }
    finally { importing = false; }
  };
  // Persist preferences only. Listening and hands-free consent reset on launch.
  const prefs = handlers.preferences;
  const keys = ['mode','engine','slot','rate','pitch','talk'];
  if (prefs) prefs.postMessage('load').then(values => {
    for (const key of keys) {
      const field = el(key);
      if (key === 'talk') field.checked = values[key] === 'true';
      else if (values[key] && (!field.options || Array.from(field.options).some(o=>o.value===values[key])))
        field.value = values[key];
      field.addEventListener('change', () => {
        const settings = Object.fromEntries(keys.map(k=>[k,k==='talk'?String(el(k).checked):el(k).value]));
        prefs.postMessage(settings).catch(()=>{downloadStatus.textContent='Cannot save settings.';});
      });
    }
    info();
  }).catch(()=>{downloadStatus.textContent='Cannot load settings.';});
}
