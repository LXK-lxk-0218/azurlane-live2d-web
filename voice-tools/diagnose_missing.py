import sqlite3, os, csv, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
db = sqlite3.connect(os.path.join(HERE, "index.sqlite3"))

fails = {
    "jinluhao_3": "9600032",
    "mojiaduoer_4": "901073",
    "sailimiye_2": "9600191",
    "sebao_2": "818011",
    "shi_3": "205162",
    "shuixinghao_2": "9600171",
    "tiancheng_cv_3": "307152",
    "u2501_2": "408151",
}

for folder, sid in fails.items():
    rows = db.execute(
        """select af.codec, af.voice_locale, count(*)
           from voice_lines vl join audio_files af on af.voice_id = vl.voice_id
           where vl.skin_id = ? group by 1,2""",
        (sid,),
    ).fetchall()
    members = db.execute(
        """select count(*) from voice_lines vl
           join audio_files af on af.voice_id = vl.voice_id
           join archive_members am on am.audio_id = af.audio_id
           where vl.skin_id = ?""",
        (sid,),
    ).fetchone()[0]
    keys = db.execute("select count(*) from voice_lines where skin_id = ?", (sid,)).fetchone()[0]
    cur = db.execute("select voice_key from voice_lines where skin_id = ? limit 6", (sid,)).fetchall()
    print(f"{folder:16} id={sid:8} voice_lines={keys:3} in_archive={members:3} codecs={rows} keys={[r[0] for r in cur]}")
