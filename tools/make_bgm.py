"""生成一段 60 秒无缝循环的 BGM（纯合成，无版权问题）。

输出：D:\\Live2D\\web\\site\\bgm\\bgm.ogg
"""
import os
import sys

import numpy as np
import soundfile as sf

sys.stdout.reconfigure(encoding="utf-8")

SR = 44100
LOOP = 60.0
XFADE = 2.0
OUT = r"D:\Live2D\web\site\bgm\bgm.ogg"

# 和弦（低音 + 三四个柔和铺底音）
CHORDS = [
    [110.00, 164.81, 261.63, 392.00],   # Am9
    [87.31, 130.81, 220.00, 329.63],    # Fmaj7
    [130.81, 196.00, 329.63, 246.94],   # Cmaj7
    [98.00, 146.83, 246.94, 329.63],    # G6
]
BELL_SCALE = [440.00, 523.25, 587.33, 659.25, 783.99]  # A 小调五声音阶


def pad(freqs, seconds):
    """带缓慢起伏的柔和铺底。"""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for i, f in enumerate(freqs):
        detune = 1.0 + (0.0015 if i % 2 else -0.0015)
        vib = 1.0 + 0.0008 * np.sin(2 * np.pi * (0.11 + 0.03 * i) * t)
        out += np.sin(2 * np.pi * f * detune * vib * t + i) / (2.4 + i * 0.6)
    env = np.minimum(1.0, t / 2.2) * np.minimum(1.0, (seconds - t) / 2.6)
    return out * env


def bells(seconds, rng):
    n = int(seconds * SR)
    out = np.zeros((2, n))
    step = 2.4
    pos = 1.0
    while pos < seconds - 3.0:
        f = BELL_SCALE[rng.integers(0, len(BELL_SCALE))]
        start = int(pos * SR)
        dur = int(2.8 * SR)
        end = min(n, start + dur)
        t = np.arange(end - start) / SR
        tone = np.sin(2 * np.pi * f * t) * np.exp(-t * 1.7)
        tone += 0.35 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 2.6)
        pan = rng.uniform(0.25, 0.75)
        out[0, start:end] += tone * (1 - pan) * 0.5
        out[1, start:end] += tone * pan * 0.5
        pos += step * rng.uniform(0.85, 1.2)
    return out


def build():
    total = LOOP + XFADE
    n = int(total * SR)
    t = np.arange(n) / SR
    mix = np.zeros((2, n))

    seg = LOOP / len(CHORDS)
    for i, chord in enumerate(CHORDS):
        start = int(i * seg * SR)
        end = min(n, int((i + 2) * seg * SR))  # 交叠 1 段，衔接自然
        block = pad(chord, (end - start) / SR)
        mix[:, start:end] += np.vstack([block, block]) * 0.5

    # 低音
    for i, chord in enumerate(CHORDS):
        start = int(i * seg * SR)
        end = min(n, int((i + 1) * seg * SR))
        tt = np.arange(end - start) / SR
        bass = np.sin(2 * np.pi * chord[0] / 2 * tt) * 0.5
        env = np.minimum(1.0, tt / 1.5) * np.minimum(1.0, ((end - start) / SR - tt) / 1.5)
        mix[:, start:end] += np.vstack([bass * env, bass * env]) * 0.32

    mix += bells(total, np.random.default_rng(7)) * 0.55

    # 头尾交叉淡化，做到无缝循环
    out = mix[:, : int(LOOP * SR)].copy()
    xf = int(XFADE * SR)
    tail = mix[:, int(LOOP * SR): int(LOOP * SR) + xf]
    fade_in = np.linspace(0, 1, xf) ** 1.4
    fade_out = 1 - fade_in
    out[:, :xf] = out[:, :xf] * fade_in + tail * fade_out

    # 轻微立体声加宽 + 归一化
    side = (out[0] - out[1]) * 0.15
    out[0] += side
    out[1] -= side
    peak = np.max(np.abs(out))
    out = out / peak * 0.55
    return out


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    audio = build().T
    # libsndfile 在 Windows 上一次性写 60 秒 Vorbis 会栈溢出，分块写才稳
    chunk = 8192
    with sf.SoundFile(OUT, mode="w", samplerate=SR, channels=2,
                      format="OGG", subtype="VORBIS") as handle:
        for start in range(0, audio.shape[0], chunk):
            handle.write(audio[start:start + chunk])
    size = os.path.getsize(OUT)
    print(f"写出 {OUT}  {size/1024:.0f} KB  {LOOP:.0f}s 循环  {SR} Hz 立体声")
    print(f"峰值 {np.max(np.abs(audio)):.2f}")


if __name__ == "__main__":
    main()
