import {voiceControls} from '../pwa/nuxel-apps/penguru/voice.js';
import assert from 'node:assert/strict';
const listeners=[],events=[],controls={},tick=ms=>new Promise(r=>setTimeout(r,ms));
let permission=false,heard='',opened=0,closed=0;
globalThis.document={hidden:false,getElementById(id){return controls[id]??={options:[],append(){},closest(){},classList:{toggle(){}},setAttribute(){}}},
  createElement:()=>({}),addEventListener(key,fn){if(key==='visibilitychange')listeners.push(fn)}};
globalThis.window={addEventListener(){},__penguruVoiceCommand(cmd){events.push(cmd);v.disarm()}};
Object.defineProperty(globalThis,'navigator',{value:{mediaDevices:{async getUserMedia(){opened++;return {getTracks:()=>[{stop(){closed++}}]}}}},configurable:true});
globalThis.AudioContext=class{
 sampleRate=16000;
 async resume(){} async close(){} createMediaStreamSource(){return {connect(){}}}
 createScriptProcessor(){return {connect(){},disconnect(){}}}
 createGain(){return {gain:{},connect(){}}}
};
const v=voiceControls(async(op,p)=>{
  if(op==='get_beak')return {config:{continuous_listening_enabled:permission}};
  assert.equal(op,'transcribe');assert.ok(p.audio);return {text:heard};
},()=>true,(text,auto,meta)=>events.push([text,meta.mode]));
controls['voice-loop'].onclick();await tick(10);assert.equal(opened,0);
permission=true;controls['voice-loop'].onclick();await tick(10);assert.ok(v.recording);
async function finish(text){heard=text;v.toggleMic();await tick(25);assert.equal(opened,closed)}
await finish('[blank_audio]');await tick(400);assert.ok(v.recording);
await finish('ambient words');await tick(400);assert.equal(events.length,0);
await finish('Penguru code sort in Python');assert.deepEqual(events,[['sort in Python','codebird']]);
await v.rearm();await tick(10);await finish('some other request');await tick(400);assert.equal(events.length,1);
await finish('Penguru stop');assert.equal(events[1],'stop');await v.rearm();assert.ok(!v.recording);
controls['voice-loop'].onclick();await tick(20);assert.ok(v.recording);
document.hidden=true;listeners.forEach(f=>f());await tick(20);
document.hidden=false;await v.rearm();assert.equal(opened,closed);assert.ok(!v.recording);
console.log('Hands-free consent, repeated wake requirement, ASR noise, stop and visibility PASS');

let unplug, release;
navigator.mediaDevices.getUserMedia = () => new Promise(resolve => {
  opened++;
  release = () => resolve({getTracks:()=>[{
    stop(){closed++},
    addEventListener(name, callback){if(name==='ended')unplug=callback}
  }]});
});
const before = opened;
v.startFixed(); v.startFixed();
assert.equal(v.captureState,'opening');
assert.equal(opened,before+1);
await v.stop(); release(); await tick(10);
assert.equal(opened,closed);
v.startFixed(); release(); await tick(10);
assert.equal(v.captureState,'listening');
unplug(); await tick(10);
assert.equal(v.captureState,'idle');
assert.equal(opened,closed);
assert.equal(events.length,2);
console.log('Duplicate open, late permission and microphone disconnect PASS');
