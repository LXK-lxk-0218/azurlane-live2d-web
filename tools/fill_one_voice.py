"""补齐某一套皮肤缺失的 flac-only 语音（转成 16-bit WAV）。"""
import io
import os
import sqlite3
import sys
import urllib.request

import soundfile as sf

sys.stdout.reconfigure(encoding="utf-8")

DB = r"D:\Live2D\voice-tools\index.sqlite3"
BASE = "https://huggingface.co/datasets/Moear/AzurLane-Voice-20261118/resolve/main/"
OUT_ROOT = r"D:\Live2D\VoicesByAction"

# 我们的文件名 -> 游戏 key
TARGETS = {
    "touch_special": "touch2",
    "touch_head": "headtouch",
    "touch_body": "touch",
}


def fill(skin_id: str, asset: str, out_stem: str, game_key: str) -> None:
    con = sqlite3.connect(DB)
    row = con.execute(
        """
        select am.shard_path, am.member_offset, af.byte_size
        from voice_lines vl
        join audio_files af on af.voice_id = vl.voice_id
        join archive_members am on am.audio_id = af.audio_id
        where vl.skin_id = (select skin_id from skins where skin_id = ?)
          and vl.voice_key = ? and af.codec = 'flac'
        limit 1
        """,
        (asset, game_key),
    ).fetchone()
    if not row:
        print(f"  {out_stem}: 库里没有 flac 版本")
        return

    shard, offset, size = row
    req = urllib.request.Request(BASE + shard.replace("\\", "/"),
                                 headers={"Range": f"bytes={offset}-{offset + size - 1}"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()

    audio, rate = sf.read(io.BytesIO(data))
    out_dir = os.path.join(OUT_ROOT, asset)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, out_stem + ".wav")
    sf.write(path, audio, rate, subtype="PCM_16")
    print(f"  {out_stem}.wav  {os.path.getsize(path)/1024:.0f} KB  {rate} Hz")


if __name__ == "__main__":
    skin_id = sys.argv[1]
    out_stem = sys.argv[2]
    game_key = TARGETS.get(out_stem, sys.argv[2])
    # 用 skin_id 当作参数；输出目录名从 manifest 里查
    import json

    man = json.load(open(r"D:\Live2D\skins.manifest.json", encoding="utf-8"))
    asset = next((s["asset"] for s in man["skins"] if str(s.get("skinId")) == skin_id), "")
    if not asset:
        raise SystemExit(f"manifest 里找不到 skinId={skin_id}")
    print(f"皮肤 {asset} ({skin_id}) 补齐 {out_stem}（游戏键 {game_key}）")
    fill(skin_id, asset, out_stem, game_key)
