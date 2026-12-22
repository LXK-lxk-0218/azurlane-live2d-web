import sys
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

SR = 44100
LOOP = 60.0
XFADE = 2.0
CHORDS = [
    [110.00, 164.81, 261.63, 392.00],
    [87.31, 130.81, 220.00, 329.63],
    [130.81, 196.00, 329.63, 246.94],
    [98.00, 146.83, 246.94, 329.63],
]


def pad(freqs, seconds):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for i, f in enumerate(freqs):
        detune = 1.0 + (0.0015 if i % 2 else -0.0015)
        vib = 1.0 + 0.0008 * np.sin(2 * np.pi * (0.11 + 0.03 * i) * t)
        out += np.sin(2 * np.pi * f * detune * vib * t + i) / (2.4 + i * 0.6)
    env = np.minimum(1.0, t / 2.2) * np.minimum(1.0, (seconds - t) / 2.6)
    return out * env


print("build start", flush=True)
total = LOOP + XFADE
n = int(total * SR)
mix = np.zeros((2, n))
print("mix allocated", flush=True)

seg = LOOP / len(CHORDS)
for i, chord in enumerate(CHORDS):
    start = int(i * seg * SR)
    end = min(n, int((i + 2) * seg * SR))
    print(f"chord {i} {start}->{end}", flush=True)
    block = pad(chord, (end - start) / SR)
    mix[:, start:end] += np.vstack([block, block]) * 0.5
print("chords done", flush=True)

for i, chord in enumerate(CHORDS):
    start = int(i * seg * SR)
    end = min(n, int((i + 1) * seg * SR))
    tt = np.arange(end - start) / SR
    bass = np.sin(2 * np.pi * chord[0] / 2 * tt) * 0.5
    env = np.minimum(1.0, tt / 1.5) * np.minimum(1.0, ((end - start) / SR - tt) / 1.5)
    mix[:, start:end] += np.vstack([bass * env, bass * env]) * 0.32
print("bass done", flush=True)

out = mix[:, : int(LOOP * SR)].copy()
xf = int(XFADE * SR)
tail = mix[:, int(LOOP * SR): int(LOOP * SR) + xf]
print("crossfade slices", out.shape, tail.shape, flush=True)
fade_in = np.linspace(0, 1, xf) ** 1.4
fade_out = 1 - fade_in
out[:, :xf] = out[:, :xf] * fade_in + tail * fade_out
print("crossfade done", flush=True)

peak = float(np.max(np.abs(out)))
print("peak", peak, flush=True)
print("ok", flush=True)
