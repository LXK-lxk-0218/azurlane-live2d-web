"""Locate the GUIDs referenced by Azur.unity in editor built-in packages.

If a GUID lives in a package, Unity resolves it after the package is imported,
so a GUID that is not in Assets/ is not necessarily broken.
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PROJECT = r"D:\Live2D\Azure-Gravure"
BUILTIN = r"D:\Unity\6000.0.30f1\Editor\Data\Resources\PackageManager\BuiltInPackages"
SCENE = os.path.join(PROJECT, "Assets", "Scenes", "Azur.unity")

GUID_RE = re.compile(r"guid: ([0-9a-f]{32})")

with open(SCENE, encoding="utf-8", errors="replace") as f:
    scene_guids = set(GUID_RE.findall(f.read()))

project_metas = {}
for root, _d, files in os.walk(os.path.join(PROJECT, "Assets")):
    for n in files:
        if n.endswith(".meta"):
            p = os.path.join(root, n)
            with open(p, encoding="utf-8", errors="replace") as f:
                m = GUID_RE.search(f.read(400))
            if m:
                project_metas[m.group(1)] = p

unresolved = [g for g in scene_guids if g not in project_metas and set(g) != {"0"}]

# index built-in packages once
pkg_metas = {}
for root, _d, files in os.walk(BUILTIN):
    for n in files:
        if n.endswith(".meta"):
            p = os.path.join(root, n)
            with open(p, encoding="utf-8", errors="replace") as f:
                m = GUID_RE.search(f.read(400))
            if m and m.group(1) in unresolved:
                pkg_metas[m.group(1)] = p

print(f"场景引用 GUID: {len(scene_guids)}   项目内命中: {len(scene_guids) - len(unresolved)}   待定位: {len(unresolved)}")
found = 0
for g in unresolved:
    if g in pkg_metas:
        found += 1
        rel = pkg_metas[g].replace(BUILTIN + os.sep, "")
        print(f"   包内命中 {g} -> {rel}")
    else:
        print(f"   ?? 未找到 {g}")
print(f"包内解析: {found}/{len(unresolved)}")
