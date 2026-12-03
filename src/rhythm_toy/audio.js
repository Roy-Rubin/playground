(() => {
  let timerId = null;
  let audioContext = null;

  function click(kind) {
    audioContext ??= new AudioContext();
    const start = audioContext.currentTime;
    const oscillator = audioContext.createOscillator();
    const gain = audioContext.createGain();
    oscillator.type = 'sine';
    oscillator.frequency.value = kind === 'accent' ? 880 : 520;
    gain.gain.setValueAtTime(kind === 'accent' ? 0.18 : 0.11, start);
    gain.gain.exponentialRampToValueAtTime(0.001, start + 0.07);
    oscillator.connect(gain).connect(audioContext.destination);
    oscillator.start(start);
    oscillator.stop(start + 0.08);
  }

  window.rhythmToy = {
    start(pattern, bpm) {
      this.stop();
      let index = 0;
      const interval = 60000 / bpm;
      const tick = () => {
        const kind = pattern[index];
        if (kind !== 'off') click(kind);
        emitEvent('rhythm-beat', {index});
        index = (index + 1) % pattern.length;
      };
      tick();
      timerId = window.setInterval(tick, interval);
    },
    stop() {
      if (timerId !== null) window.clearInterval(timerId);
      timerId = null;
    },
  };
})();
