"""Batch-fetch voice tracks for every skin listed in the folder map.

Usage:
    python fetch_many.py [max_workers]

Reads  ..\AzurLaneLive2D-皮肤对照.csv  (built by build_skin_map.py) and writes
..\Voices\<皮肤目录>\<voice_key>.ogg for each mapped skin.
"""
import csv
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV_PATH = os.path.join(ROOT, "AzurLaneLive2D-皮肤对照.csv")
VOICE_ROOT = os.path.join(ROOT, "Voices")


def fetch(row):
    folder = row["皮肤目录"]
    skin_id = row["skin_id"]
    out = os.path.join(VOICE_ROOT, folder)
    if os.path.isdir(out) and os.listdir(out):
        return folder, "skip"
    r = subprocess.run(
        [sys.executable, os.path.join(HERE, "fetch_voice.py"), skin_id, out],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return folder, ("ok" if r.returncode == 0 else "fail")


def main() -> int:
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    print(f"{len(rows)} skins mapped, {workers} workers")
    ok = skip = fail = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, (folder, status) in enumerate(pool.map(fetch, rows), 1):
            if status == "ok":
                ok += 1
            elif status == "skip":
                skip += 1
            else:
                fail += 1
                print(f"  fail: {folder}")
            if i % 20 == 0 or i == len(rows):
                print(f"  {i}/{len(rows)}  ok={ok} skip={skip} fail={fail}", flush=True)
    print(f"done: ok={ok} skip={skip} fail={fail}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
