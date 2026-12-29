import assert from 'node:assert/strict';
import {modelLibrary} from '../pwa/nuxel-apps/penguru/model-library.js';
class Element {
  children = [];
  append(...items){this.children.push(...items)}
  replaceChildren(...items){this.children=items}
  setAttribute(){} addEventListener(){} removeEventListener(){} focus(){} remove(){}
  find(text){return this.textContent?.startsWith(text)?this:this.children.map(c=>c.find(text)).find(Boolean)}
}
const bulk=new Element(),body=new Element();
globalThis.document={body,createElement:()=>new Element(),createTextNode:()=>new Element(),
  getElementById:()=>bulk,querySelector:()=>null,addEventListener(){},removeEventListener(){}};
let tick;
globalThis.setInterval=fn=>{tick=fn};
const cards=['chatbird','codebird','sonarbird'].map(model_id=>({model_id,variants:[{variant_id:'one',
  size_bytes:123,license:{spdx:'test'},download_allowed:true,source_revision:'abc',status:'not_installed'}]}));
const starts=[];
let active=null, cancelled=false;
const lib=modelLibrary(new Element(),async (op,p)=>{
  if(op==='start_download'){
    assert.equal(active,null);
    starts.push(p.model_id);
    active=p.model_id;
    return {job_id:active};
  }
  if(op==='cancel_download'){if(active===p.job_id) cancelled=true;return {}}
  if(op==='download_status'){assert.equal(active,p.job_id);active=null;return {job:{state:cancelled?'cancelled':'ready'}}}
  if(op==='list_models')return {models:cards};
  throw Error(op);
});
lib.render(cards,true,{}, {free_storage:1});
assert.ok(bulk.find('Accept all').disabled);
lib.render(cards,true,{}, {free_storage:3e9});
const run=bulk.find('Accept all').onclick();
assert.equal(starts.length,0);
body.find('Accept listed licenses').onclick();
await run;
assert.deepEqual(starts,['chatbird']);
await tick();
assert.deepEqual(starts,['chatbird','codebird']);
await bulk.find('Cancel all').onclick();
await tick();
await tick();
assert.ok(cancelled);
assert.equal(starts.length,2);
assert.equal(active,null);
console.log('Storage gate, consent, sequential model downloads and cancellation PASS');
