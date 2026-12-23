import recording from './engine.wav?url';

// Engine, tyres and horn. The engine is a recording of a real four-cylinder car, played faster and slower with the revs; it is only
// fetched once somebody drives. Its credit is in the list of cars and in licenses.txt.
const GEARS = [0, 32, 58, 88, 124, 166, 400];               // km/h where the gearbox changes up
const REVS = 2616;                                          // of the recording, per minute
export function makeEngine() {
  let ctx = null, on = false, muted = false, revs = 0, voice = 1, parts = null, source = null;
  const gain = (value, to) => { const g = ctx.createGain(); g.gain.value = value; g.connect(to); return g; }, filter = (type, f, to, q = 0.7) => { const b = ctx.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; b.connect(to); return b; };
  function start() {
    ctx = new (window.AudioContext ?? window.webkitAudioContext)();
    const out = gain(1, ctx.destination), engine = gain(0, out), body = filter('lowshelf', 160, engine), tone = filter('lowpass', 900, body);
    body.gain.value = 5;
    // tyres on asphalt: soft noise
    const n = ctx.sampleRate * 2, noise = ctx.createBuffer(1, n, ctx.sampleRate), a = noise.getChannelData(0), road = gain(0, out), hiss = ctx.createBufferSource();
    for (let i = 0; i < n; i++) a[i] = Math.random() * 2 - 1;
    Object.assign(hiss, { buffer: noise, loop: true });
    hiss.connect(filter('lowpass', 420, road, 0.3));
    hiss.start();
    // two notes, dulled like a horn behind a grille
    const horn = gain(0, out), grille = filter('lowpass', 2100, filter('highpass', 330, horn), 1.2);
    for (const [f, v] of [[405, 0.5], [508, 0.42]]) { const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; o.connect(gain(v, grille)); o.start(); }
    parts = { out, engine, body, tone, road, horn };
    fetch(recording).then((r) => r.arrayBuffer()).then((b) => ctx.decodeAudioData(b)).then((buffer) => { source = ctx.createBufferSource(); Object.assign(source, { buffer, loop: true }); source.connect(tone); source.start(); }).catch((e) => console.warn('engine sound', e));
  }
  const quiet = () => { if (parts) for (const g of [parts.engine, parts.road, parts.horn]) g.gain.setTargetAtTime(0, ctx.currentTime, 0.08); };
  document.addEventListener('visibilitychange', () => { if (document.hidden) quiet(); });
  return {
    // inside a click or key press, or the browser keeps it silent
    wake() { try { if (!ctx) start(); ctx.resume(); } catch (e) { console.warn('sound', e); } },
    // pitch: a bigger engine sounds a little deeper
    run(value, pitch = 1) { on = value; voice = pitch; if (!on) quiet(); },
    get muted() { return muted; },
    set muted(m) { muted = m; if (m) quiet(); },
    get context() { return ctx; },
    get parts() { return parts; },
    get playing() { return !!source; },
    horn(value) { if (parts && !muted) parts.horn.gain.setTargetAtTime(value ? 0.2 : 0, ctx.currentTime, value ? 0.012 : 0.03); },
    quiet,
    update(dt, kmh, throttle) {
      if (!parts || !on || muted || document.hidden) return;
      let gear = 1;
      while (gear < GEARS.length - 2 && kmh > GEARS[gear]) gear++;
      const low = gear === 1 ? 0 : GEARS[gear - 1] * 0.62, want = kmh < 2 ? throttle * 0.28 : 0.06 + 0.94 * Math.min(1, Math.max(0, (kmh - low) / (GEARS[gear] - low)));
      revs += (want - revs) * Math.min(1, dt * 6);
      const t = ctx.currentTime, set = (p, v) => p.setTargetAtTime(v, t, 0.04);
      if (source) set(source.playbackRate, ((1050 + revs * 3900) / REVS) * voice);
      set(parts.tone.frequency, 750 + revs * 2100 + throttle * 1900);
      set(parts.engine.gain, 0.42 + 0.3 * throttle + 0.12 * revs);
      set(parts.road.gain, Math.min(0.3, (kmh / 130) * 0.22));
    },
  };
}
