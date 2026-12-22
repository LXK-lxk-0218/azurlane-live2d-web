"""统计 271 套模型贴图的分辨率与像素量，评估清晰度。"""
import os
import struct
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D\AzurLaneLive2D\Live2D"


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(33)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    width, height = struct.unpack(">II", head[16:24])
    return width, height


sizes = Counter()
per_skin = []
area_total = 0

for skin in sorted(os.listdir(ROOT)):
    tex_dir = os.path.join(ROOT, skin, "textures")
    if not os.path.isdir(tex_dir):
        continue
    files = [f for f in os.listdir(tex_dir) if f.lower().endswith(".png")]
    area = 0
    dims = []
    for name in files:
        size = png_size(os.path.join(tex_dir, name))
        if not size:
            continue
        w, h = size
        area += w * h
        dims.append((name, w, h))
        sizes[f"{w}x{h}"] += 1
    if area:
        per_skin.append((skin, len(files), area, dims))
        area_total += area

per_skin.sort(key=lambda x: x[2], reverse=True)
n = len(per_skin)
print(f"模型数: {n}")
print(f"贴图总数: {sum(s[1] for s in per_skin)}")
print("\n分辨率分布（按贴图数量）:")
for dim, count in sizes.most_common(10):
    print(f"  {dim:12} {count:4} 张")

avg = area_total / n
print(f"\n单模型平均像素量: {avg/1e6:.2f} MP  (≈ {int(avg**0.5)}×{int(avg**0.5)} 等效正方形)")

print("\n最大的 5 套:")
for skin, cnt, area, dims in per_skin[:5]:
    detail = ", ".join(f"{w}x{h}" for _, w, h in dims[:3])
    print(f"  {skin:16} {cnt} 张  {area/1e6:.1f} MP  [{detail}]")

print("\n最小的 5 套:")
for skin, cnt, area, dims in per_skin[-5:]:
    detail = ", ".join(f"{w}x{h}" for _, w, h in dims[:3])
    print(f"  {skin:16} {cnt} 张  {area/1e6:.1f} MP  [{detail}]")

bis = next((s for s in per_skin if s[0] == "bisimai_2"), None)
if bis:
    print("\nbisimai_2:", bis[1], "张,", f"{bis[2]/1e6:.1f} MP", bis[3])
