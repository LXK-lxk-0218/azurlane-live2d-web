"""Fetch per-skin voice tracks from Moear/AzurLane-Voice-20261118 by HTTP Range.

Usage:
    python fetch_voice.py <skin_id> <out_dir> [--to-wav]

Each track is pulled with a Range request using archive_members.member_offset
and audio_files.byte_size, so only the needed bytes are downloaded.

By default only the mirror Ogg takes are used. A few skins only exist as the
lossless jp-cdn FLAC re-decode; pass --to-wav to fetch those and transcode them
to 16-bit WAV (the viewer cannot decode FLAC). Requires the soundfile package.
"""
import io
import os
import sqlite3
import sys
import urllib.request

BASE = "https://huggingface.co/datasets/Moear/AzurLane-Voice-20261118/resolve/main/"
HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    skin_id = str(sys.argv[1])
    out_dir = sys.argv[2]
    to_wav = "--to-wav" in sys.argv
    codec = "flac" if to_wav else "vorbis"
    ext = ".wav" if to_wav else ".ogg"
    if to_wav:
        import soundfile as sf  # imported lazily: only needed for the FLAC fallback

    db = sqlite3.connect(os.path.join(HERE, "index.sqlite3"))
    db.row_factory = sqlite3.Row
    # The archive carries two takes per key: the mirror Ogg (codec vorbis, member
    # "<bank>/<skin>/<key>.ogg") and a lossless jp-cdn FLAC re-decode ("..._1.flac").
    # The viewer only decodes ogg/mp3/wav, so keep the vorbis take only.
    raw = db.execute(
        """
        select vl.voice_key, vl.is_extra, af.byte_size, af.codec,
               af.duration_seconds, am.shard_path, am.member_offset, af.audio_id,
               am.member_path
        from voice_lines vl
        join audio_files af on af.voice_id = vl.voice_id
        join archive_members am on am.audio_id = af.audio_id
        where vl.skin_id = ? and af.codec = ?
        order by vl.voice_key, (am.member_path like '%.ogg') desc, am.member_path
        """,
        (skin_id, codec),
    ).fetchall()
    # one file per key: prefer the plain "<...>.ogg" mirror member over extra takes
    dedup, rows = set(), []
    for r in raw:
        if r["voice_key"] in dedup:
            continue
        dedup.add(r["voice_key"])
        rows.append(r)

    if not rows:
        print(f"no tracks for skin_id {skin_id}")
        return 1

    os.makedirs(out_dir, exist_ok=True)
    done = skipped = failed = 0
    total = 0
    for r in rows:
        key = r["voice_key"]
        name = f"{key}{ext}"
        path = os.path.join(out_dir, name)
        if os.path.exists(path):
            if to_wav or os.path.getsize(path) == r["byte_size"]:
                skipped += 1
                continue
        url = BASE + r["shard_path"].replace("\\", "/")
        start = r["member_offset"]
        end = start + r["byte_size"] - 1
        req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
            if len(data) != r["byte_size"]:
                print(f"  ! {name}: got {len(data)} of {r['byte_size']} bytes")
                failed += 1
                continue
            if to_wav:
                audio, rate = sf.read(io.BytesIO(data), always_2d=False)
                sf.write(path, audio, rate, subtype="PCM_16")
            else:
                with open(path, "wb") as f:
                    f.write(data)
            done += 1
            total += len(data)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! {name}: {exc}")
            failed += 1

    print(f"skin {skin_id}: {len(rows)} tracks, fetched {done}, reused {skipped}, failed {failed}, {total/1024/1024:.1f} MB new")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
