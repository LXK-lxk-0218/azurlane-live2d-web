"""移除调试钩子 __agReset / debugResetAll（保留自动复位逻辑本身）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
SKINS = rf"{DEMO}\src\skins.ts"
MODEL = rf"{DEMO}\src\lappmodel.ts"

with io.open(SKINS, encoding="utf-8", newline="") as f:
    skins = f.read()

hook = """  (window as unknown as { __agReset?: () => void }).__agReset = () => {
    currentModel()?.debugResetAll();
  };

"""
if hook in skins:
    skins = skins.replace(hook, "", 1)
    print("skins.ts: 已移除 __agReset 钩子")
else:
    print("skins.ts: 未找到钩子（可能已删）")

with io.open(SKINS, "w", encoding="utf-8", newline="") as f:
    f.write(skins)

with io.open(MODEL, encoding="utf-8", newline="") as f:
    model = f.read()

pattern = re.compile(
    r"  /\*\*\n   \* 手动复位（调试用）：部件透明度 \+ 变体参数\n   \*/\n  public debugResetAll\(\): void \{.*?\n  \}\n\n",
    re.S,
)
if pattern.search(model):
    model = pattern.sub("", model, count=1)
    print("lappmodel.ts: 已移除 debugResetAll")
else:
    print("lappmodel.ts: 未找到 debugResetAll")

with io.open(MODEL, "w", encoding="utf-8", newline="") as f:
    f.write(model)

left = [l.strip() for l in skins.splitlines() if "__agReset" in l]
print("残留 __agReset:", left)
left2 = [l.strip() for l in model.splitlines() if "debugResetAll" in l]
print("残留 debugResetAll:", left2)
