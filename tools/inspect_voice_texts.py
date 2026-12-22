"""Inspect the voice_texts table so we can build a speech-bubble dataset."""
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")

DB = r"D:\Live2D\voice-tools\index.sqlite3"
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row

for name in ("voice_texts", "voice_lines"):
    row = con.execute("select sql from sqlite_master where name=?", (name,)).fetchone()
    print("=" * 20, name)
    print(row["sql"] if row else "missing")

print("\nvoice_texts count:", con.execute("select count(*) from voice_texts").fetchone()[0])
for r in con.execute("select * from voice_texts limit 3"):
    print(dict(r))

print("\n样例：某个皮肤的台词（bisimai_2 = 405011）")
rows = con.execute(
    """select vl.voice_key, vl.voice_id, vt.*
       from voice_lines vl join voice_texts vt on vt.voice_id = vl.voice_id
       where vl.skin_id = '405011' limit 6"""
).fetchall()
for r in rows:
    d = dict(r)
    print({k: (v[:60] + "…" if isinstance(v, str) and len(v) > 60 else v) for k, v in d.items()})
