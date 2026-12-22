"""用真实 manifest 模拟搜索逻辑，检查单字与关键词命中情况。"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

MAN = r"D:\Live2D\skins.manifest.json"

skins = json.load(open(MAN, encoding="utf-8"))["skins"]


def haystack(e):
    return " ".join(
        str(x) for x in (
            e.get("asset", ""),
            e.get("skinId", ""),
            e.get("ship", ""),
            e.get("shipZh", ""),
            e.get("skin", ""),
            e.get("skinZh", ""),
        )
        if x
    ).lower()


def search(q):
    terms = [t for t in q.strip().lower().replace("\u3000", " ").split(" ") if t]
    if not terms:
        return skins
    return [e for e in skins if all(t in haystack(e) for t in terms)]


QUERIES = ["欧", "欧根", "企业", "泳池", "微醺", "ougen", "405", "bsm", "ei", "大凤", "毒苹果", "欧根 泳池", "ougen 8", "Z23"]

for q in QUERIES:
    hits = search(q)
    sample = [f'{e["asset"]}({e.get("shipZh") or e.get("ship")}·{e.get("skinZh") or e.get("skin")})' for e in hits[:3]]
    print(f"{q!r:14} 命中 {len(hits):3}  例: {'; '.join(sample) if sample else '（无）'}")

print()
# 单字覆盖检查：所有单字都对得上至少一条
single = [e["asset"][0] for e in skins]
print("单字符测试:", {c: len(search(c)) for c in ["欧", "企", "大", "绫", "a", "z", "0"]})
