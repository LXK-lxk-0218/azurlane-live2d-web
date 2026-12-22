"""清理排查用的开关与调试方法，只保留正式修复逻辑。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
MODEL = rf"{DEMO}\src\lappmodel.ts"
SKINS = rf"{DEMO}\src\skins.ts"
ok = True

# ---------------- lappmodel.ts ----------------
with io.open(MODEL, encoding="utf-8", newline="") as f:
    m = f.read()

# 1) 去掉 fixesEnabled 守卫（保留功能，恒为启用）
m = m.replace(
    """    if (this._pendingParameterReset) {
      this._pendingParameterReset = false;
      if (LAppModel.fixesEnabled()) {
        this.resetVariantParameters();
      }
    }""",
    """    if (this._pendingParameterReset) {
      this._pendingParameterReset = false;
      this.resetVariantParameters();
    }""",
)

m = m.replace(
    "if (priority == LAppDefine.PriorityForce && LAppModel.fixesEnabled()) {",
    "if (priority == LAppDefine.PriorityForce) {",
)

m = m.replace(
    """  public resetPartOpacities(): void {
    if (!LAppModel.fixesEnabled()) {
      return;
    }
""",
    """  public resetPartOpacities(): void {
""",
)

# 2) 删除 fixesEnabled + debugLogArmParts
pattern = re.compile(
    r"  /\*\* 排查开关：URL 带 \?nofix=1 时关闭残影修复，用于判断是否由修复引起 \*/\n"
    r"  private static fixesEnabled\(\): boolean \{.*?\n  \}\n\n"
    r"  /\*\* 调试：打印手臂相关部件透明度 \*/\n"
    r"  public debugLogArmParts\(\): void \{.*?\n  \}\n",
    re.S,
)
if pattern.search(m):
    m = pattern.sub("", m, count=1)
    print("lappmodel.ts: 已删除 fixesEnabled / debugLogArmParts")
else:
    print("lappmodel.ts: !! 未找到调试块")
    ok = False

with io.open(MODEL, "w", encoding="utf-8", newline="") as f:
    f.write(m)

# ---------------- skins.ts ----------------
with io.open(SKINS, encoding="utf-8", newline="") as f:
    s = f.read()

# 3) 删除 URL 参数读取块
pattern2 = re.compile(
    r"  // 排查用：\?nofix=1 关闭残影修复；\?plain=1 关闭全部自定义逻辑\n"
    r"  const params = new URL\(location\.href\)\.searchParams;\n"
    r"  if \(params\.get\('nofix'\) === '1'\) \{.*?\n  \}\n"
    r"  if \(params\.get\('plain'\) === '1'\) \{.*?\n  \}\n"
    r"  if \(params\.get\('debugparts'\) === '1'\) \{.*?\n  \}\n",
    re.S,
)
if pattern2.search(s):
    s = pattern2.sub("", s, count=1)
    print("skins.ts: 已删除 URL 排查参数")
else:
    print("skins.ts: !! 未找到 URL 参数块")
    ok = False

# 4) 去掉 plain 判断，恢复正常初始化
s = s.replace(
    """if ((window as unknown as { __agPlain?: boolean }).__agPlain !== true) {
    ensureExpressions(model);
  }""",
    "  ensureExpressions(model);",
)
s = s.replace(
    """if ((window as unknown as { __agPlain?: boolean }).__agPlain !== true) {
    preparePartParameters(model);
  }""",
    "  preparePartParameters(model);",
)

with io.open(SKINS, "w", encoding="utf-8", newline="") as f:
    f.write(s)

for name, text in (("lappmodel.ts", m), ("skins.ts", s)):
    left = [
        l.strip()
        for l in text.splitlines()
        if any(k in l for k in ("fixesEnabled", "__agNoFix", "__agPlain", "debugLogArmParts", "debugparts", "nofix", "plain=1"))
    ]
    print(f"{name} 残留: {left}")

sys.exit(0 if ok else 1)
