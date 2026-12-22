"""检查中文名的冲突与可疑条目。"""
import csv
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

man = json.load(open(r"D:\Live2D\skins.manifest.json", encoding="utf-8"))["skins"]
tpl = json.load(open(r"D:\Live2D\voice-tools\ship_skin_template_cn.json", encoding="utf-8"))
rows = list(csv.DictReader(open(r"D:\Live2D\AzurLaneLive2D-皮肤对照.csv", encoding="utf-8-sig")))

WATCH = {"Amagi", "Amagi(CV)", "Crescent", "Niizuki", "Yorck", "York", "Kaga", "Kaga(BB)"}
print("== 译名冲突相关条目 ==")
for s in man:
    if (s.get("ship") or "") in WATCH:
        t = tpl.get(str(s.get("skinId")), {})
        print("  {0:16} ship={1:12} shipZh={2} skinZh={3} CN名={4} group={5}".format(
            s["asset"], s.get("ship"), s.get("shipZh"), s.get("skinZh"),
            t.get("name"), t.get("ship_group")))

print()
print("== CN 模板 ship_group 与对照表 角色ID 不一致 ==")
bad = []
for r in rows:
    sid = r["skin_id"]
    gid = r.get("角色ID(ship_group)", "")
    t = tpl.get(sid)
    if not t:
        continue
    if str(t.get("ship_group", "")) != str(gid):
        bad.append((r["皮肤目录"], sid, gid, t.get("ship_group"), r.get("角色")))
print("数量:", len(bad))
for b in bad[:20]:
    print("  ", b)

print()
print("== 缺 skinZh 的 22 条 ==")
for s in man:
    if not s.get("skinZh"):
        t = tpl.get(str(s.get("skinId")), {})
        print("  {0:18} {1:42} skinId={2} CN模板={3!r}".format(
            s["asset"], s.get("skin", ""), s.get("skinId"), t.get("name")))
