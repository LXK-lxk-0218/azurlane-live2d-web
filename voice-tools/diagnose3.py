import csv, os, sqlite3, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
db = sqlite3.connect(os.path.join(HERE, "index.sqlite3"))

for folder, sid in (("aersasi_3", "805031"), ("ailunsamuna_3", "101451"), ("ougen_8", "403034")):
    print("=" * 30, folder, sid)
    rows = db.execute(
        """select vl.voice_key, af.byte_size, af.voice_locale, af.take_key, am.member_path
           from voice_lines vl join audio_files af on af.voice_id=vl.voice_id
           join archive_members am on am.audio_id=af.audio_id
           where vl.skin_id=? order by vl.voice_key, am.member_path""",
        (sid,),
    ).fetchall()
    print(f"db rows: {len(rows)}")
    for r in rows[:8]:
        print("   db:", r)
    d = os.path.join(ROOT, "Voices", folder)
    files = sorted(os.listdir(d)) if os.path.isdir(d) else []
    print(f"disk files: {len(files)} ->", files[:8])
    print("   sizes:", [(f, os.path.getsize(os.path.join(d, f))) for f in files[:5]])
