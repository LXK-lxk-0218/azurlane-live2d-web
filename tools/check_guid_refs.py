"""Check that every script/asset GUID referenced by the scene or settings exists.

Unity resolves references by GUID; a missing GUID shows up as a broken reference
or "missing script" after import, so this is a cheap pre-flight check.
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PROJECT = r"D:\Live2D\Azure-Gravure"
ASSETS = os.path.join(PROJECT, "Assets")
TARGETS = [
    os.path.join(ASSETS, "Scenes", "Azur.unity"),
    os.path.join(PROJECT, "ProjectSettings", "GraphicsSettings.asset"),
    os.path.join(PROJECT, "ProjectSettings", "QualitySettings.asset"),
]

GUID_RE = re.compile(r"guid: ([0-9a-f]{32})")

meta_guids = {}
for root, _dirs, files in os.walk(ASSETS):
    for name in files:
        if not name.endswith(".meta"):
            continue
        path = os.path.join(root, name)
        with open(path, encoding="utf-8", errors="replace") as f:
            head = f.read(400)
        m = re.search(r"guid: ([0-9a-f]{32})", head)
        if m:
            meta_guids[m.group(1)] = path

print(f"项目内 .meta 数量: {len(meta_guids)}")

total = 0
missing = {}
for target in TARGETS:
    if not os.path.exists(target):
        print(f"{os.path.basename(target)}: 不存在")
        continue
    with open(target, encoding="utf-8", errors="replace") as f:
        text = f.read()
    guids = set(GUID_RE.findall(text))
    total += len(guids)
    for g in guids:
        if g in meta_guids:
            continue
        if set(g) <= {"0"} or g.endswith("e000000000000000") or g.endswith("f000000000000000"):
            continue  # built-in resources / null
        missing.setdefault(g, []).append(os.path.basename(target))

print(f"引用到的 GUID 总数(去重): {total}")
print(f"项目内找不到的 GUID: {len(missing)}")
for g, where in list(missing.items())[:10]:
    print(f"   {g} <- {', '.join(sorted(set(where)))}")
