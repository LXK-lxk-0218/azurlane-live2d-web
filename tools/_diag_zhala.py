"""单个皮肤的资源体检：zhala_2。"""
import json
import os
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D\AzurLaneLive2D\Live2D\zhala_2"
NAME = "zhala_2"
model_json = os.path.join(ROOT, f"{NAME}.model3.json")

print("模型目录:", ROOT)
print("顶层文件:", sorted(os.listdir(ROOT)))

with open(model_json, encoding="utf-8") as f:
    j = json.load(f)

refs = j.get("FileReferences", {})
print("\nmodel3.json 版本:", j.get("Version"), " Name:", j.get("Name"))
print("Moc:", refs.get("Moc"))
print("Textures:", refs.get("Textures"))
print("Physics:", refs.get("Physics"))
print("Pose:", refs.get("Pose"))
print("DisplayInfo:", refs.get("DisplayInfo"))
print("Expressions:", refs.get("Expressions"))
print("Groups:", j.get("Groups"))
print("HitAreas:", j.get("HitAreas"))

problems = []


def check(path, label):
    full = os.path.join(ROOT, path)
    if not os.path.isfile(full):
        problems.append(f"缺失: {label} -> {path}")
        return None
    return full


moc = check(refs.get("Moc", ""), "moc3")
if moc:
    with open(moc, "rb") as f:
        head = f.read(8)
    print("\nmoc3 头:", head[:4], "版本字节:", head[4], "大小:", os.path.getsize(moc))

for t in refs.get("Textures") or []:
    p = check(t, "texture")
    if p:
        with open(p, "rb") as f:
            head = f.read(33)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            problems.append(f"贴图不是 PNG: {t}")
        else:
            w, h = struct.unpack(">II", head[16:24])
            print(f"  贴图 {t}: {w}x{h}  {os.path.getsize(p)/1024:.0f} KB")

if refs.get("Physics"):
    p = check(refs["Physics"], "physics")
    if p:
        try:
            json.load(open(p, encoding="utf-8"))
            print("  physics3.json 可解析")
        except Exception as e:
            problems.append(f"physics3.json 解析失败: {e}")

for group, items in (refs.get("Motions") or {}).items():
    for m in items:
        f = m.get("File", "")
        p = check(f, f"motion({group})")
        if p:
            try:
                json.load(open(p, encoding="utf-8"))
            except Exception as e:
                problems.append(f"动作 {f} 解析失败: {e}")

for e in refs.get("Expressions") or []:
    f = e.get("File", "")
    p = check(f, "expression")
    if p:
        try:
            json.load(open(p, encoding="utf-8"))
        except Exception as ex:
            problems.append(f"表情 {f} 解析失败: {ex}")

print("\n动作组:", {k: len(v) for k, v in (refs.get("Motions") or {}).items()})
print("\n问题数:", len(problems))
for p in problems:
    print("  -", p)
