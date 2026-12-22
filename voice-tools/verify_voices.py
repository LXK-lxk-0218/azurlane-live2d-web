"""Verify (and optionally repair) the Voices folders against index.sqlite3.

Usage:
    python verify_voices.py           # report only
    python verify_voices.py --fix     # refetch any missing/short track

For every skin in the folder map it compares the expected vorbis takes with what
is on disk (name + exact byte size) and prints a per-skin summary.
"""
import csv
import os
import sqlite3
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV_PATH = os.path.join(ROOT, "AzurLaneLive2D-皮肤对照.csv")
VOICE_ROOT = os.path.join(ROOT, "Voices")

DB_PATH = os.path.join(HERE, "index.sqlite3")
db = sqlite3.connect(DB_PATH)


def expected(skin_id):
    # one connection per call: sqlite connections are thread-bound
    local = sqlite3.connect(DB_PATH)
    try:
        rows = local.execute(
            """
            select vl.voice_key, af.byte_size, am.member_path
            from voice_lines vl
            join audio_files af on af.voice_id = vl.voice_id
            join archive_members am on am.audio_id = af.audio_id
            where vl.skin_id = ? and af.codec = 'vorbis'
            order by vl.voice_key, (am.member_path like '%.ogg') desc, am.member_path
            """,
            (skin_id,),
        ).fetchall()
        # keep a single take per key, same rule as fetch_voice.py
        out, seen = [], set()
        for key, size, _ in rows:
            if key in seen:
                continue
            seen.add(key)
            out.append((key, size))
        return out
    finally:
        local.close()


def check(row):
    folder, skin_id = row["皮肤目录"], row["skin_id"]
    exp = expected(skin_id)
    out = os.path.join(VOICE_ROOT, folder)
    missing, bad = [], []
    have = {}
    if os.path.isdir(out):
        for f in os.listdir(out):
            p = os.path.join(out, f)
            if os.path.isfile(p):
                have[f] = os.path.getsize(p)
    if not exp:
        # FLAC-only skin: we transcode it to WAV, so count those instead
        local = sqlite3.connect(DB_PATH)
        try:
            flac_keys = [
                k
                for (k,) in local.execute(
                    """select distinct vl.voice_key from voice_lines vl
                       join audio_files af on af.voice_id = vl.voice_id
                       where vl.skin_id = ? and af.codec = 'flac'""",
                    (skin_id,),
                )
            ]
        finally:
            local.close()
        wavs = [n for n in have if n.lower().endswith(".wav")]
        if flac_keys:
            missing = [f"{k}.wav" for k in flac_keys if f"{k}.wav" not in have]
        return folder, skin_id, len(flac_keys), missing, [], []
    for key, size in exp:
        name = f"{key}.ogg"
        if name not in have:
            missing.append(name)
        elif have[name] != size:
            bad.append(name)
    extra = [n for n in have if n not in {f"{k}.ogg" for k, _ in exp}]
    return folder, skin_id, len(exp), missing, bad, extra


def main():
    fix = "--fix" in sys.argv
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    problems = []
    empty = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for i, (folder, skin_id, exp_n, missing, bad, extra) in enumerate(
            pool.map(check, rows), 1
        ):
            if exp_n == 0:
                empty.append(folder)
            if missing or bad or extra:
                problems.append((folder, skin_id, missing, bad, extra))
            if i == len(rows):
                print(f"checked {i} skins")

    total_tracks = sum(len(expected(r["skin_id"])) for r in rows)
    print(f"skins in map: {len(rows)}  expected tracks: {total_tracks}")
    print(f"skins with nothing in archive: {len(empty)} {empty[:10]}")
    print(f"skins with gaps: {len(problems)}")
    for folder, skin_id, missing, bad, extra in problems[:20]:
        print(f"  {folder} ({skin_id}): missing={len(missing)} short={len(bad)} extra={len(extra)}")

    if fix and problems:
        print("repairing ...")
        for folder, skin_id, *_ in problems:
            if expected(skin_id):
                subprocess.run(
                    [sys.executable, os.path.join(HERE, "fetch_voice.py"), skin_id,
                     os.path.join(VOICE_ROOT, folder)],
                    capture_output=True,
                )
        print("repair pass done, re-run without --fix to confirm")


if __name__ == "__main__":
    main()
