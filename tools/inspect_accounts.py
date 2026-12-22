"""Report whether Unity Hub has a cached login (no secrets printed)."""
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")

path = os.path.join(os.environ["APPDATA"], "UnityHub", "accounts.db")
if not os.path.exists(path):
    print("accounts.db 不存在")
    raise SystemExit(0)

con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
print("tables:", tables)
for t in tables:
    n = con.execute(f'select count(*) from "{t}"').fetchone()[0]
    cols = [c[1] for c in con.execute(f'PRAGMA table_info("{t}")')]
    print(f"  {t}: {n} rows, columns={cols}")
    if n and "user" in t.lower():
        for row in con.execute(f'select * from "{t}" limit 5'):
            print("   row keys:", [c for c, _ in zip(cols, row)][:6])
