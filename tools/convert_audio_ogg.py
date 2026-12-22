"""把游戏里导出的 wav/mp3 批量转成 ogg（体积小，浏览器原生支持）。

用法：
    python tools/convert_audio_ogg.py <源目录> <输出目录> [--keep-name]

例：
    python tools/convert_audio_ogg.py "D:\\AL_bgm\\wav" "D:\\Live2D\\web\\site\\bgm"
"""
import os
import sys

import soundfile as sf

sys.stdout.reconfigure(encoding="utf-8")

CHUNK = 8192  # libsndfile 一次性写长 Vorbis 会栈溢出，必须分块


def convert(src: str, dst: str) -> None:
    audio, rate = sf.read(src, always_2d=True)
    channels = audio.shape[1]
    with sf.SoundFile(dst, mode="w", samplerate=rate, channels=channels,
                      format="OGG", subtype="VORBIS") as handle:
        for start in range(0, audio.shape[0], CHUNK):
            handle.write(audio[start:start + CHUNK])


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 1

    src_root = os.path.abspath(sys.argv[1])
    dst_root = os.path.abspath(sys.argv[2])
    if not os.path.isdir(src_root):
        print(f"源目录不存在: {src_root}")
        return 1
    os.makedirs(dst_root, exist_ok=True)

    count = 0
    for name in sorted(os.listdir(src_root)):
        stem, ext = os.path.splitext(name)
        if ext.lower() not in (".wav", ".mp3", ".flac", ".m4a", ".aiff"):
            continue
        dst = os.path.join(dst_root, stem + ".ogg")
        if os.path.exists(dst):
            print(f"跳过（已存在）: {stem}.ogg")
            continue
        try:
            convert(os.path.join(src_root, name), dst)
            print(f"{name} -> {stem}.ogg  {os.path.getsize(dst)/1024:.0f} KB")
            count += 1
        except Exception as exc:  # noqa: BLE001
            print(f"失败 {name}: {exc}")

    print(f"\n完成：转换 {count} 个")
    return 0


if __name__ == "__main__":
    sys.exit(main())
