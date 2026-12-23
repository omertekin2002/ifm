// Engine and horn, made in the browser: no sound files. Quiet until somebody drives.
const GEARS = [0, 32, 58, 88, 124, 166, 400];               // km/h where the gearbox changes up
export function makeEngine() {
  let ctx = null, on = false, muted = false, revs = 0.1, parts = null;
  const start = () => {
    ctx = new (window.AudioContext ?? window.webkitAudioContext)();
    const out = ctx.createGain(), tone = ctx.createBiquadFilter(), engine = ctx.createGain(), horn = ctx.createGain(), osc = (type, f, to, gain) => { const o = ctx.createOscillator(), g = ctx.createGain(); o.type = type; o.frequency.value = f; g.gain.value = gain; o.connect(g).connect(to); o.start(); return o; };
    tone.type = 'lowpass';
    tone.Q.value = 1.5;
    engine.gain.value = horn.gain.value = 0;
    tone.connect(engine).connect(out);
    horn.connect(out);
    const limit = ctx.createDynamicsCompressor();
    out.connect(limit).connect(ctx.destination);
    parts = { out, tone, engine, horn, low: osc('triangle', 20, tone, 0.9), main: osc('sawtooth', 40, tone, 0.5), rough: osc('sawtooth', 41, tone, 0.3), high: osc('square', 80, tone, 0.12) };
    osc('sawtooth', 415, horn, 0.5);
    osc('sawtooth', 520, horn, 0.45);
  };
  const quiet = () => { if (parts) for (const g of [parts.engine, parts.horn]) g.gain.setTargetAtTime(0, ctx.currentTime, 0.06); };
  addEventListener('visibilitychange', () => { if (document.hidden) quiet(); });
  return {
    // inside a click or key press, or the browser keeps it silent
    wake() { try { if (!ctx) start(); ctx.resume(); } catch { muted = true; } },
    run(value) { on = value; if (!on) quiet(); },
    get muted() { return muted; },
    set muted(m) { muted = m; if (m) quiet(); },
    horn(value) { if (parts && !muted) parts.horn.gain.setTargetAtTime(value ? 0.16 : 0, ctx.currentTime, 0.012); },
    quiet,
    update(dt, kmh, throttle) {
      if (!parts || !on || muted || document.hidden) return;
      let gear = 1;
      while (gear < GEARS.length - 2 && kmh > GEARS[gear]) gear++;
      const low = gear === 1 ? 0 : GEARS[gear - 1] * 0.62, want = kmh < 2 ? 0.04 + throttle * 0.3 : 0.1 + 0.9 * Math.min(1, Math.max(0, (kmh - low) / (GEARS[gear] - low)));
      revs += (want - revs) * Math.min(1, dt * 7);
      const f = 27 + revs * 165, t = ctx.currentTime, set = (p, v) => p.setTargetAtTime(v, t, 0.03);
      set(parts.low.frequency, f / 2);
      set(parts.main.frequency, f);
      set(parts.rough.frequency, f * 1.012);
      set(parts.high.frequency, f * 2);
      set(parts.tone.frequency, 170 + revs * 750 + throttle * 420);
      set(parts.engine.gain, 0.05 + 0.06 * throttle + 0.045 * revs);
    },
  };
}
