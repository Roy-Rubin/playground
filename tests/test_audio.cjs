// Regression tests for the shared-clock audio scheduler.
// Run: node tests/test_audio.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../src/rhythm_toy/audio.js'), 'utf8');

function browser() {
  const timers = new Map(), voices = [], events = [];
  let nextId = 0, context;
  function param() { return {
    values: [],
    setValueAtTime(v,t) { this.values.push([v,t]); },
    linearRampToValueAtTime(v,t) { this.values.push([v,t]); },
    exponentialRampToValueAtTime(v,t) { this.values.push([v,t]); },
  }; }
  class AudioContext {
    state = 'running';
    currentTime = 10;
    destination = {};
    constructor() { context = this; }
    resume() { return Promise.resolve(); }
    createOscillator() {
      const o = {frequency:param(), stopped:false, connect(node){return node;},
        disconnect(){}, start(t){this.startTime=t;}, stop(){this.stopped=true;}};
      voices.push(o); return o;
    }
    createGain(){ return {gain:param(), connect(){}, disconnect(){}}; }
  }
  const window = {
    setTimeout(fn,ms){const id=++nextId; timers.set(id,{fn,ms}); return id;},
    clearTimeout(id){timers.delete(id);},
    addEventListener(){},
  };
  const document = {addEventListener(){}};
  vm.runInNewContext(source,{window,document,AudioContext,
    emitEvent:(name,args)=>events.push([name,args]),console});
  return {audio:window.rhythmToy,voices,events,timers,
    advance(ms){ context.currentTime += ms/1000;
      const current=[...timers]; timers.clear();
      current.forEach(([id,t])=>t.fn());
    },
    simulate(milliseconds, step=25){
      for(let i=0;i<milliseconds;i+=step) this.advance(step);
    },
  };
}

function close(actual,expected,epsilon=1e-7){
  assert.ok(Math.abs(actual-expected)<epsilon, `${actual} != ${expected}`);
}
function triangleStarts(b){
  return b.voices.filter(v=>v.type==='triangle').map(v=>v.startTime);
}
function clickStarts(b){
  return b.voices.filter(v=>v.frequency.values[0][0]===360).map(v=>v.startTime);
}
async function run(name,fn){await fn(); console.log('PASS',name);}

(async()=>{
  await run('simple playback scheduled on audio clock',async()=>{
    const b=browser();
    await b.audio.start(['accent','normal','off','normal'],120);
    b.simulate(4100);
    const starts=triangleStarts(b);
    assert.ok(starts.length>=6);
    for(let i=0;i<starts.length;i++){
      // silent third beat every four positions
      const beatIndex = i + Math.floor((i+1)/3);
      close(starts[i],10+beatIndex*0.5);
    }
    b.audio.stop();
    assert.equal(b.timers.size,0);
  });
  await run('three beats share one four-click cycle for repeated cycles',async()=>{
    const b=browser();
    await b.audio.startTogether(['accent','normal','normal'],4,120);
    b.simulate(8200);
    const rhythm=triangleStarts(b), clicks=clickStarts(b);
    assert.ok(rhythm.length>=12 && clicks.length>=16);
    for(let i=0;i<rhythm.length;i++) close(rhythm[i],10+i*2/3);
    for(let i=0;i<clicks.length;i++) close(clicks[i],10+i*0.5);
    close(rhythm[3],clicks[4]);
    b.audio.stop();
  });
  await run('four beats match four clicks exactly',async()=>{
    const b=browser();
    await b.audio.startTogether(['normal','normal','normal','normal'],4,100);
    b.simulate(5000);
    const rhythm=triangleStarts(b), clicks=clickStarts(b);
    assert.ok(rhythm.length>=8);
    for(let i=0;i<rhythm.length;i++) close(rhythm[i],clicks[i]);
  });
  await run('long timer delay never shifts absolute audio beat times',async()=>{
    const b=browser();
    await b.audio.startTogether(['normal','normal','normal'],4,120);
    b.advance(340);
    b.simulate(3000);
    const rhythm=triangleStarts(b);
    assert.ok(rhythm.length>=4);
    for(let i=0;i<rhythm.length;i++) close(rhythm[i],10+i*2/3);
  });
  await run('stopping and restarting leaves only the current scheduler',async()=>{
    const b=browser();
    await b.audio.startTogether(['normal','normal','normal'],4,100);
    assert.equal(b.timers.size,1);
    b.audio.stop();
    assert.equal(b.timers.size,0);
    await b.audio.start(['normal','off','off','off'],100);
    assert.equal(b.timers.size,1);
    b.audio.stop();
  });
})().catch(e=>{console.error(e);process.exitCode=1;});
