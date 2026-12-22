"""排查开关：?plain=1 关闭全部自定义逻辑；?debugparts=1 在控制台打印手臂部件透明度。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
MODEL = rf"{DEMO}\src\lappmodel.ts"
SKINS = rf"{DEMO}\src\skins.ts"
ok = True


def sub(path, old, new, label):
    global ok
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if new in text:
        print(f"  {label}: 已存在")
        return
    if old not in text:
        print(f"  {label}: !! 锚点缺失")
        ok = False
        return
    text = text.replace(old, new, 1)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"  {label}: 完成")


# 1) plain 模式下连表达式、拖动反馈都跳过
sub(
    MODEL,
    """  private static fixesEnabled(): boolean {
    return (window as unknown as { __agNoFix?: boolean }).__agNoFix !== true;
  }""",
    """  private static fixesEnabled(): boolean {
    const w = window as unknown as { __agNoFix?: boolean; __agPlain?: boolean };
    return w.__agNoFix !== true && w.__agPlain !== true;
  }

  /** 调试：打印手臂相关部件透明度 */
  public debugLogArmParts(): void {
    if (this._model == null) {
      return;
    }
    const lines: string[] = [];
    const count: number = this._model.getPartCount();
    for (let i = 0; i < count; i++) {
      const name = this._model.getPartId(i).getString().s;
      if (name.indexOf('Arm') < 0) continue;
      lines.push(`${name}=${this._model.getPartOpacityByIndex(i).toFixed(3)}`);
    }
    console.log('[parts]', lines.join(' '));
  }""",
    "plain 开关 + 调试方法",
)

# 2) 前端读取参数
sub(
    SKINS,
    """  // 排查用：?nofix=1 关闭残影修复相关逻辑
  if (new URL(location.href).searchParams.get('nofix') === '1') {
    (window as unknown as { __agNoFix?: boolean }).__agNoFix = true;
    console.warn('[skins] nofix=1：已关闭残影修复逻辑');
  }""",
    """  // 排查用：?nofix=1 关闭残影修复；?plain=1 关闭全部自定义逻辑
  const params = new URL(location.href).searchParams;
  if (params.get('nofix') === '1') {
    (window as unknown as { __agNoFix?: boolean }).__agNoFix = true;
    console.warn('[skins] nofix=1：已关闭残影修复逻辑');
  }
  if (params.get('plain') === '1') {
    (window as unknown as { __agPlain?: boolean }).__agPlain = true;
    console.warn('[skins] plain=1：已关闭全部自定义逻辑');
  }
  if (params.get('debugparts') === '1') {
    window.setInterval(() => {
      const model = currentModel();
      if (model && model.isReady && model.isReady()) {
        model.debugLogArmParts();
      }
    }, 2000);
    console.warn('[skins] debugparts=1：每 2 秒打印一次手臂部件透明度');
  }""",
    "读取参数",
)

# 3) plain 模式跳过expression与拖动反馈
sub(
    SKINS,
    "  ensureExpressions(model);\n  preparePartParameters(model);",
    """  const plainMode = (window as unknown as { __agPlain?: boolean }).__agPlain === true;
  if (!plainMode) {
    ensureExpressions(model);
    preparePartParameters(model);
  }""",
    "plain 跳过表情/拖动反馈",
)

sys.exit(0 if ok else 1)
