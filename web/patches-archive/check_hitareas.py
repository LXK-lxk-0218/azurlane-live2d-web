"""Check which Azur Lane models actually contain the Touch* drawables."""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D\AzurLaneLive2D\Live2D"
NAMES = (b"TouchHead", b"TouchBody", b"TouchSpecial")

stats = {n.decode(): 0 for n in NAMES}
total = 0
missing = []

for skin in sorted(os.listdir(ROOT)):
    moc = os.path.join(ROOT, skin, f"{skin}.moc3")
    if not os.path.isfile(moc):
        continue
    total += 1
    with open(moc, "rb") as f:
        blob = f.read()
    found = {n.decode(): (n in blob) for n in NAMES}
    for name, ok in found.items():
        if ok:
            stats[name] += 1
    if not any(found.values()):
        missing.append(skin)

print(f"模型总数: {total}")
for name, count in stats.items():
    print(f"  含 {name:13}: {count:3}  ({count * 100 // max(total, 1)}%)")
print(f"三个都没有: {len(missing)}")
if missing:
    print("   ", ", ".join(missing[:15]))
