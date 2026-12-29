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
