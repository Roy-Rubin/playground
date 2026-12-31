// Browser-independent behavior checks: node tests/test_audio.cjs
const cases = [];
function test(name, run) { cases.push({name, run}); }
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../src/rhythm_toy/audio.js'), 'utf8');

function browser({suspended = false, resumePromise} = {}) {
  const oscillators = [], gains = [], events = [], timers = new Map(), listeners = {};
  let nextTimer = 0, resumes = 0, context;
  function parameter() {
    return {
      values: [],
      setValueAtTime(value, time) { this.values.push(['set', value, time]); },
      linearRampToValueAtTime(value, time) { this.values.push(['linear', value, time]); },
      exponentialRampToValueAtTime(value, time) { this.values.push(['exponential', value, time]); },
    };
  }
  class AudioContext {
    state = suspended ? 'suspended' : 'running';
    currentTime = 10;
    constructor() { context = this; }
    destination = {};
    resume() { resumes += 1; this.state = 'running'; return resumePromise || Promise.resolve(); }
    createOscillator() {
      const oscillator = {frequency: parameter(), stops: [], connect(node) {return node;}, disconnect() {},
        start(time) {this.startTime = time;}, stop(time) {this.stops.push(time);}};
      oscillators.push(oscillator);
      return oscillator;
    }
    createGain() {
      const gain = {gain: parameter(), connect() {}, disconnect() {}};
      gains.push(gain);
      return gain;
    }
  }
  const window = {
    setTimeout(callback, delay) { const id = ++nextTimer; timers.set(id, {callback, delay}); return id; },
    clearTimeout(id) {timers.delete(id);},
    addEventListener(name, listener) {listeners[name] = listener;},
  };
  const document = {addEventListener(name, listener) {listeners[name] = listener;}};
  vm.runInNewContext(source, {window, document, AudioContext, emitEvent: (name, args) => events.push([name, args]), console});
  return {audio: window.rhythmToy, oscillators, gains, events, timers, listeners, resumes: () => resumes,
    tick() {const [id, timer] = timers.entries().next().value; timers.delete(id); context.currentTime += timer.delay / 1000; timer.callback();}};
}

test('normal beat has a clear harmonic timbre, higher base gain and headroom', async () => {
  const b = browser();
  await b.audio.start(['normal'], 200);
  assert.deepEqual(b.oscillators.map(o => o.type), ['triangle', 'sine']);
  assert.deepEqual(b.oscillators.map(o => o.frequency.values[0][1]), [640, 1280]);
  const peak = b.gains.reduce((sum, gain) => sum + gain.gain.values[1][1], 0);
  assert.ok(peak > 0.5 && peak < 0.8);
  assert.ok(b.gains[0].gain.values[2][2] - 10 >= 0.14);
  assert.ok(b.oscillators.every(o => o.stops[0] - 10 < 0.3));
  assert.ok(Math.abs([...b.timers.values()][0].delay - 300) < 0.001);
});

test('rests remain silent; accents are audibly distinct from normal beats', async () => {
  const b = browser();
  await b.audio.start(['off', 'normal', 'accent'], 100);
  assert.equal(b.oscillators.length, 0);
  assert.equal(b.events[0][1].index, 0);
  b.tick();
  const normalLevel = b.gains[0].gain.values[1][1];
  b.tick();
  assert.equal(b.oscillators[2].frequency.values[0][1], 960);
  assert.ok(b.gains[2].gain.values[1][1] > normalLevel);
  assert.equal(b.events[2][1].index, 2);
});

test('live pattern and BPM edits preserve beat position and replace the timer', async () => {
  const b = browser();
  await b.audio.start(['normal', 'off'], 100);
  b.audio.update(['normal', 'accent'], 120);
  assert.equal(b.timers.size, 1);
  assert.equal([...b.timers.values()][0].delay, 500);
  b.tick();
  assert.equal(b.events[1][1].index, 1);
  assert.equal(b.oscillators[2].frequency.values[0][1], 960);
  b.audio.setBpm(999);
  assert.equal([...b.timers.values()][0].delay, 300);
});

test('stop clears playback and voices; repeated starts create one loop', async () => {
  const b = browser();
  await b.audio.start(['normal'], 100);
  await b.audio.start(['accent'], 100);
  assert.equal(b.timers.size, 1);
  b.audio.stop();
  assert.equal(b.timers.size, 0);
  assert.ok(b.oscillators.every(o => o.stops.includes(undefined)));
});

test('user gestures unlock audio; a stop during pending resume cannot restart it', async () => {
  let resolve;
  const b = browser({suspended: true, resumePromise: new Promise(r => {resolve = r;})});
  b.listeners.pointerdown();
  assert.equal(b.resumes(), 1);
  const start = b.audio.start(['normal'], 100);
  b.audio.stop();
  resolve();
  await start;
  assert.equal(b.timers.size, 0);
  assert.equal(b.oscillators.length, 0);
});

test('three over four shares a cycle and places both tracks evenly without drift', async () => {
  const b = browser();
  await b.audio.startTogether(['normal', 'normal', 'normal'], 4, 120);
  for (let i = 0; i < 60; i++) b.tick();
  const bear = b.oscillators.filter(o => o.type === 'triangle').map(o => o.startTime);
  const clicks = b.oscillators.filter(o => o.frequency.values[0][1] === 360).map(o => o.startTime);
  assert.ok(bear.length > 20 && clicks.length > 20);
  for (let i = 0; i < bear.length; i++) assert.ok(Math.abs(bear[i] - (10 + i * 2 / 3)) < 1e-9);
  for (let i = 0; i < clicks.length; i++) assert.ok(Math.abs(clicks[i] - (10 + i * .5)) < 1e-9);
  assert.equal(bear[0], clicks[0]);
  assert.equal(bear[3], clicks[4]);
  b.audio.stop();
  assert.equal(b.timers.size, 0);
});

test('together mode supports matching and extreme counts and live rests', async () => {
  for (const [beats, clicks] of [[2, 2], [4, 16], [2, 16]]) {
    const b = browser();
    await b.audio.startTogether(Array(beats).fill('off'), clicks, 100);
    assert.equal(b.oscillators.length, 1); // only metronome
    b.audio.updateTogether(Array(beats).fill('normal'));
    for (let i = 0; i < clicks + beats; i++) b.tick();
    assert.ok(b.oscillators.some(o => o.type === 'triangle'));
    b.audio.setBpm(200);
    assert.equal(b.timers.size, 1);
    b.audio.stop();
  }
});

(async () => {
  for (const {name, run} of cases) {
    await run();
    console.log(`PASS ${name}`);
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
