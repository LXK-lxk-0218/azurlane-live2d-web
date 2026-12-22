"""修补体检脚本：跳过非目录项 + 统计孤儿语音的键名分布。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\tools\audit_motion_voice.py"

with io.open(PATH, encoding="utf-8") as f:
    text = f.read()

if "if not os.path.isdir(model_dir):" not in text:
    text = text.replace(
        "for skin in sorted(os.listdir(MODELS)):\n    model_dir = os.path.join(MODELS, skin)",
        "for skin in sorted(os.listdir(MODELS)):\n    model_dir = os.path.join(MODELS, skin)\n    if not os.path.isdir(model_dir):\n        continue",
        1,
    )
    print("已跳过非目录项")
else:
    print("已存在跳过逻辑")

# 孤儿语音按键名统计
if "orphan_counter" not in text:
    text = text.replace(
        'rows = []\n',
        'from collections import Counter\n\nrows = []\norphan_counter = Counter()\n',
        1,
    )
    text = text.replace(
        "        if stem not in groups:\n            orphan_voices.append((skin, stem))",
        "        if stem not in groups:\n            orphan_voices.append((skin, stem))\n            orphan_counter[stem] += 1",
        1,
    )
    text = text.replace(
        'print(f"有语音但没有对应动作组（孤儿语音）: {len(orphan_voices)} 条")',
        'print(f"有语音但没有对应动作组（孤儿语音）: {len(orphan_voices)} 条")\n'
        'print("  最常见的孤儿键:", ", ".join(f"{k}×{v}" for k, v in orphan_counter.most_common(10)))',
        1,
    )
    print("已加孤儿统计")

with io.open(PATH, "w", encoding="utf-8") as f:
    f.write(text)
