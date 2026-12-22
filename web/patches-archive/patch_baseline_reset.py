"""残影修复第四轮：复位目标从「模型默认值」改成「待机稳定后的基线状态」。

原因：zhala_2 这类模型的默认参数会让几套图层的部件同时可见（游戏里靠动作参数隐藏），
直接复位到 moc3 默认值就出现「图层错位 / 部件飞走 / 重复」。
改为在模型加载完、待机跑稳 1 秒后抓一次「正确外观」作为基线，之后往这个基线复位。
"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
MODEL = rf"{DEMO}\src\lappmodel.ts"

with io.open(MODEL, encoding="utf-8", newline="") as f:
    text = f.read()

ok = True


def sub(old, new, label):
    global text, ok
    if new in text:
        print(f"  {label}: 已存在")
        return
    if old not in text:
        print(f"  {label}: !! 锚点缺失")
        ok = False
        return
    text = text.replace(old, new, 1)
    print(f"  {label}: 完成")


# 1) 基线字段
sub(
    "  private _partDefaults: number[] | null = null;",
    """  private _partDefaults: number[] | null = null;

  /** 待机稳定后的「正确外观」基线：参数名 → 值，以及部件透明度 */
  private _baselineParams: Array<{ i: number; name: string; v: number }> | null = null;
  private _baselineParts: number[] | null = null;
  private _loadedAt = 0;""",
    "基线字段",
)

# 2) 加载完成时记录时间
sub(
    """            this._state = LoadStep.CompleteSetup;
            // 这个瞬间的部件透明度就是默认外观，记下来用于跨动作复位
            this.capturePartDefaults();""",
    """            this._state = LoadStep.CompleteSetup;
            // 这个瞬间的部件透明度就是默认外观，记下来用于跨动作复位
            this.capturePartDefaults();
            this._loadedAt = performance.now();""",
    "记录加载时间",
)

# 3) update 里抓基线（待机跑稳 1 秒后）
sub(
    """    // ポーズの設定
    if (this._pose != null) {""",
    """    // 待机跑稳 1 秒后抓一次基线：这是「看起来正常」的状态，
    // 之后切动作就往它复位（直接回 moc3 默认值可能让多套图层同时可见）
    if (
      this._baselineParams == null &&
      this._loadedAt > 0 &&
      performance.now() - this._loadedAt > 1000
    ) {
      this.captureBaseline();
    }

    // ポーズの設定
    if (this._pose != null) {""",
    "抓基线",
)

# 4) 基线抓取方法
sub(
    """  /**
   * 把「变体参数」复位到默认值。""",
    """  /**
   * 记录待机稳定后的参数与部件透明度，作为复位基线
   */
  private captureBaseline(): void {
    if (this._model == null) {
      return;
    }
    const params: Array<{ i: number; name: string; v: number }> = [];
    const count: number = this._model.getParameterCount();
    for (let i = 0; i < count; i++) {
      params.push({
        i,
        name: this._model.getParameterId(i).getString().s,
        v: this._model.getParameterValueByIndex(i),
      });
    }
    const parts: number[] = [];
    const partCount: number = this._model.getPartCount();
    for (let i = 0; i < partCount; i++) {
      parts.push(this._model.getPartOpacityByIndex(i));
    }
    this._baselineParams = params;
    this._baselineParts = parts;
  }

  /**
   * 把「变体参数」复位到默认值。""",
    "基线方法",
)

# 5) resetVariantParameters 换成基线优先
old_body = re.compile(
    r"  public resetVariantParameters\(\): void \{.*?\n  \}\n",
    re.S,
)
new_body = """  public resetVariantParameters(): void {
    if (this._model == null) {
      return;
    }
    const keep = /^(ParamAngleX|ParamAngleY|ParamAngleZ|ParamBodyAngleX|ParamBodyAngleY|ParamBodyAngleZ|ParamEyeBallX|ParamEyeBallY|ParamBreath|ParamEyeLOpen|ParamEyeROpen|ParamMouthOpenY|ParamMouthForm|ParamCheek)$/;

    // 有基线就用基线（待机稳定时的样子），否则退回 moc3 默认值
    if (this._baselineParams != null) {
      for (const p of this._baselineParams) {
        if (keep.test(p.name)) {
          continue;
        }
        this._model.setParameterValueByIndex(p.i, p.v);
      }
      return;
    }

    const count: number = this._model.getParameterCount();
    for (let i = 0; i < count; i++) {
      const name: string = this._model.getParameterId(i).getString().s;
      if (keep.test(name)) {
        continue;
      }
      this._model.setParameterValueByIndex(i, this._model.getParameterDefaultValue(i));
    }
  }
"""
if old_body.search(text):
    text = old_body.sub(new_body, text, count=1)
    print("  resetVariantParameters 改为基线优先: 完成")
else:
    print("  resetVariantParameters: !! 未找到")
    ok = False

# 6) resetPartOpacities 也优先用基线
old_parts = re.compile(
    r"  public resetPartOpacities\(\): void \{.*?\n  \}\n",
    re.S,
)
new_parts = """  public resetPartOpacities(): void {
    if (!LAppModel.fixesEnabled()) {
      return;
    }
    if (this._model == null) {
      return;
    }
    const source = this._baselineParts ?? this._partDefaults;
    if (source == null) {
      return;
    }
    const count = Math.min(source.length, this._model.getPartCount());
    for (let i = 0; i < count; i++) {
      this._model.setPartOpacityByIndex(i, source[i]);
    }
  }
"""
if old_parts.search(text):
    text = old_parts.sub(new_parts, text, count=1)
    print("  resetPartOpacities 改为基线优先: 完成")
else:
    print("  resetPartOpacities: !! 未找到")
    ok = False

with io.open(MODEL, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
