(() => {
  let timerId = null;
  let audioContext = null;
  let pattern = [];
  let bpm = 100;
  let index = 0;
  let playing = false;
  let generation = 0;
  let nextBeatAt = 0;
  let together = false;
  let clicks = 4;
  let pulse = 0;
  let pulsesPerCycle = 0;
  let cycleStart = 0;

  function gcd(a, b) { return b ? gcd(b, a % b) : a; }

  const voices = new Set();

  // Unlock in the browser gesture, before the Python round trip.
  function unlock() {
    audioContext ??= new AudioContext();
    return audioContext.state === 'suspended' ? audioContext.resume() : Promise.resolve();
  }

  function tone(kind, start, scale = 1) {
    const accent = kind === 'accent';
    const frequency = accent ? 960 : 640;
    const duration = accent ? 0.18 : 0.15;
    // Triangle + a quiet octave gives the normal beat presence on small speakers.
    // Combined peaks stay below 0.8; tails cannot overlap even at 200 BPM.
    for (const [type, multiple, level] of [
      ['triangle', 1, (accent ? 0.60 : 0.54) * scale],
      ['sine', 2, (accent ? 0.16 : 0.12) * scale],
    ]) {
      const oscillator = audioContext.createOscillator();
      const gain = audioContext.createGain();
      oscillator.type = type;
      oscillator.frequency.setValueAtTime(frequency * multiple, start);
      gain.gain.setValueAtTime(0, start);
      gain.gain.linearRampToValueAtTime(level, start + 0.004);
      gain.gain.exponentialRampToValueAtTime(0.001, start + duration);
      gain.gain.linearRampToValueAtTime(0, start + duration + 0.01);
      oscillator.connect(gain).connect(audioContext.destination);
      voices.add(oscillator);
      oscillator.onended = () => {
        voices.delete(oscillator);
        oscillator.disconnect();
        gain.disconnect();
      };
      oscillator.start(start);
      oscillator.stop(start + duration + 0.015);
    }
  }

  function tick() {
    if (!playing) return;
    const scheduledAt = nextBeatAt;
    const kind = pattern[index];
    if (kind !== 'off') tone(kind, scheduledAt);
    emitEvent('rhythm-beat', {index});
    index = (index + 1) % pattern.length;
    // Advance on the audio clock so browser timer variation does not accumulate.
    nextBeatAt += 60 / bpm;
    timerId = window.setTimeout(
      tick, Math.max(0, (nextBeatAt - audioContext.currentTime) * 1000),
    );
  }

  function clickTone(start) {
    const oscillator = audioContext.createOscillator();
    const gain = audioContext.createGain();
    oscillator.type = 'sine';
    oscillator.frequency.setValueAtTime(360, start);
    gain.gain.setValueAtTime(0, start);
    gain.gain.linearRampToValueAtTime(0.14, start + 0.004);
    gain.gain.exponentialRampToValueAtTime(0.001, start + 0.065);
    gain.gain.linearRampToValueAtTime(0, start + 0.07);
    oscillator.connect(gain).connect(audioContext.destination);
    voices.add(oscillator);
    oscillator.onended = () => { voices.delete(oscillator); oscillator.disconnect(); gain.disconnect(); };
    oscillator.start(start);
    oscillator.stop(start + 0.075);
  }

  function tickTogether() {
    if (!playing || !together) return;
    const step = pulse % pulsesPerCycle;
    const beatStep = pulsesPerCycle / pattern.length;
    const clickStep = pulsesPerCycle / clicks;
    const beat = step % beatStep === 0 ? step / beatStep : -1;
    const click = step % clickStep === 0 ? step / clickStep : -1;
    const at = cycleStart + pulse * (clicks * 60 / bpm) / pulsesPerCycle;
    if (beat >= 0 && pattern[beat] !== 'off') tone(pattern[beat], at, 0.75);
    if (click >= 0) clickTone(at);
    emitEvent('rhythm-together', {beat, click});
    pulse += 1;
    // Skip silent subdivisions instead of accumulating timer rounding errors.
    while (pulse % beatStep !== 0 && pulse % clickStep !== 0) pulse += 1;
    const next = cycleStart + pulse * (clicks * 60 / bpm) / pulsesPerCycle;
    timerId = window.setTimeout(tickTogether, Math.max(0, (next - audioContext.currentTime) * 1000));
  }

  function validBpm(value) {
    return Number.isFinite(value) ? Math.min(200, Math.max(40, value)) : bpm;
  }

  window.rhythmToy = {
    unlock,
    async start(newPattern, newBpm) {
      this.stop();
      if (!Array.isArray(newPattern) || !newPattern.length) return;
      pattern = [...newPattern];
      bpm = validBpm(newBpm);
      index = 0;
      const thisGeneration = generation;
      await unlock();
      if (generation !== thisGeneration) return;
      playing = true;
      nextBeatAt = audioContext.currentTime;
      tick();
    },
    async startTogether(newPattern, newClicks, newBpm) {
      this.stop();
      if (!Array.isArray(newPattern) || newPattern.length < 2 || newPattern.length > 4 ||
          !Number.isInteger(newClicks) || newClicks < 2 || newClicks > 16) return;
      pattern = [...newPattern];
      clicks = newClicks;
      bpm = validBpm(newBpm);
      const thisGeneration = generation;
      await unlock();
      if (generation !== thisGeneration) return;
      together = true;
      playing = true;
      pulse = 0;
      pulsesPerCycle = pattern.length * clicks / gcd(pattern.length, clicks);
      cycleStart = audioContext.currentTime;
      tickTogether();
    },
    updateTogether(newPattern) {
      if (together && Array.isArray(newPattern) && newPattern.length === pattern.length) {
        pattern = [...newPattern];
      }
    },
    update(newPattern, newBpm = bpm) {
      if (Array.isArray(newPattern) && newPattern.length) {
        pattern = [...newPattern];
        index %= pattern.length;
      }
      this.setBpm(newBpm);
    },
    setBpm(value) {
      bpm = validBpm(value);
      if (playing && together) {
        window.clearTimeout(timerId);
        // Restart both tracks together at the new speed.
        pulse = 0;
        cycleStart = audioContext.currentTime + 60 / bpm;
        timerId = window.setTimeout(tickTogether, 60000 / bpm);
      } else if (playing) {
        window.clearTimeout(timerId);
        nextBeatAt = audioContext.currentTime + 60 / bpm;
        timerId = window.setTimeout(tick, 60000 / bpm);
      }
    },
    stop() {
      generation += 1;
      playing = false;
      together = false;
      if (timerId !== null) window.clearTimeout(timerId);
      timerId = null;
      nextBeatAt = 0;
      for (const oscillator of voices) oscillator.stop();
      voices.clear();
    },
  };

  const unlockFromGesture = () => unlock().catch(error => console.warn('Audio could not start:', error));
  document.addEventListener('pointerdown', unlockFromGesture, {capture: true});
  document.addEventListener('keydown', unlockFromGesture, {capture: true});
  window.addEventListener('pagehide', () => window.rhythmToy.stop());
})();
