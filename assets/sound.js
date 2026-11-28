// Procedural Web Audio API sound effects (zero external audio files needed)
class SoundEngine {
  constructor() {
    this.ctx = null;
    this.enabled = true;
  }

  _ensure() {
    if (!this.enabled) return null;
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) this.ctx = new AC();
    }
    if (this.ctx && this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  _tone(freq, dur, type = "square", gain = 0.08, delay = 0) {
    const ctx = this._ensure();
    if (!ctx) return;
    const t = ctx.currentTime + delay;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, t);
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + dur);
    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + dur);
  }

  tick(urgent = false) {
    this._tone(urgent ? 980 : 640, 0.04, "triangle", urgent ? 0.06 : 0.03);
  }

  beep() {
    this._tone(780, 0.06, "sine", 0.06);
  }

  moduleCleared() {
    this._tone(523.25, 0.1, "triangle", 0.09, 0);
    this._tone(659.25, 0.12, "triangle", 0.09, 0.09);
    this._tone(783.99, 0.18, "triangle", 0.1, 0.18);
  }

  strike() {
    this._tone(170, 0.18, "sawtooth", 0.12, 0);
    this._tone(130, 0.25, "sawtooth", 0.12, 0.14);
  }

  defused() {
    [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => {
      this._tone(f, 0.22, "triangle", 0.1, i * 0.1);
    });
  }

  boom() {
    const ctx = this._ensure();
    if (!ctx) return;
    const dur = 0.7;
    const bufferSize = ctx.sampleRate * dur;
    const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < bufferSize; i++) {
      data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (ctx.sampleRate * 0.22));
    }
    const noise = ctx.createBufferSource();
    noise.buffer = buffer;
    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = 340;
    const g = ctx.createGain();
    g.gain.value = 0.35;
    noise.connect(filter);
    filter.connect(g);
    g.connect(ctx.destination);
    noise.start();
  }
}

export const sound = new SoundEngine();
