"""Cuts the seamless engine loop of the page (src/engine.wav) out of "Car Engine Loop 96kHz, 4s" by qubodup, CC BY 3.0
(https://opengameart.org/content/car-engine-loop-96khz-4s): python engine_loop.py engine-loop-1.wav"""
import os, sys, wave
import numpy as np
from scipy.signal import butter, resample_poly, sosfiltfilt
w = wave.open(sys.argv[1]); raw = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, 3)
x = (np.pad(raw, ((0, 0), (1, 0))).copy().view("<i4").reshape(-1, w.getnchannels()) / 2 ** 31).mean(1); assert w.getframerate() == 96000
x = resample_poly(sosfiltfilt(butter(2, 30, "high", fs=96000, output="sos"), x), 1, 4); rate = 24000
fade, first = int(.35 * rate), int(.3 * rate); best = (-1, 0)
for n in range(int(2.6 * rate), int(3.2 * rate)):                       # length at which the end sounds most like the beginning
    a, b = x[first:first + fade], x[first + n:first + n + fade]
    if len(b) < fade: break
    best = max(best, (float(a @ b / np.sqrt((a @ a) * (b @ b))), n))
like, n = best; t = np.linspace(0, 1, fade); s = x[first:first + n].copy(); k = np.sqrt(1 + 2 * t * (1 - t) * (like - 1)); s[:fade] = (s[:fade] * t + x[first + n:first + n + fade] * (1 - t)) / np.maximum(k, .5)
# even out the loudness over the loop, or it pulses
env = np.sqrt(np.convolve(np.concatenate([s[-3000:], s, s[:3000]]) ** 2, np.ones(4800) / 4800, "same"))[3000:-3000]; s *= env.mean() / env; s *= .16 / s.std(); s = np.clip(s, -.98, .98)
o = wave.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../src/engine.wav"), "wb"); o.setparams((1, 2, rate, 0, "NONE", "")); o.writeframes((s * 32767).astype("<i2").tobytes()); o.close()
d = np.abs(np.diff(np.concatenate([s, s[:1]]))); print(f"{n / rate:.2f} s, ends {like:.2f} alike, step at the seam {d[-1]:.4f}, usual step {np.median(d):.4f}, 99 % {np.quantile(d, .99):.4f}, peak {abs(s).max():.2f}")
