"""残影修复第五轮（精准版）：
- 只复位「新动作不驱动」的参数，新动作会写的参数一律不碰（避免 zhala_2 的部件飞走）
- 去掉部件透明度复位（这类残留实际是参数造成的，部件复位反而有风险）
"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

MODEL = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\lappmodel.ts"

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


# 1) 字段：当前动作驱动的参数集合
sub(
    "  private _pendingParameterReset = false;",
    "  private _pendingParameterReset = false;\n\n  /** 当前动作会驱动的参数名，复位时要跳过它们 */\n  private _motionParamIds: Set<string> | null = null;",
    "字段",
)

# 2) startMotion：去掉部件复位、记录动作参数集合
old_force = """    // 启动任何新动作之前，先把部件透明度和变体参数复位，避免上一条动作的贴图残留遮挡
    if (priority == LAppDefine.PriorityForce && LAppModel.fixesEnabled()) {
      // 新动作可能是几 MB 的 json，加载期间旧动作仍在写参数，这里先停掉它
      this._motionManager.stopAllMotions();
    }
    this.resetPartOpacities();
    this._pendingParameterReset = true;"""
new_force = """    // 启动新动作前先停掉旧动作：新动作可能是几 MB 的 json，加载期间旧动作还在写参数
    if (priority == LAppDefine.PriorityForce && LAppModel.fixesEnabled()) {
      this._motionManager.stopAllMotions();
    }
    this._pendingParameterReset = true;"""
sub(old_force, new_force, "startMotion 开头")

old_before = """    // 加载完成、真正开始播放的这一帧再复位一次（覆盖加载期间的写入）
    this.resetPartOpacities();
    this._pendingParameterReset = true;

    return this._motionManager.startMotionPriority("""
new_before = """    // 记录这个动作会驱动的参数，复位时跳过它们
    this._motionParamIds = this.collectMotionParameterIds(motion);
    this._pendingParameterReset = true;

    return this._motionManager.startMotionPriority("""
sub(old_before, new_before, "开始前记录参数集")

# 3) 收集方法 + 精准复位
old_reset = re.compile(r"  public resetVariantParameters\(\): void \{.*?\n  \}\n", re.S)
new_reset = """  /**
   * 收集某个动作会驱动的参数名（getParameterFadeInTime 对未驱动的参数返回 -1）
   */
  private collectMotionParameterIds(motion: CubismMotion): Set<string> {
    const ids = new Set<string>();
    if (this._model == null || motion == null) {
      return ids;
    }
    const count: number = this._model.getParameterCount();
    for (let i = 0; i < count; i++) {
      const id = this._model.getParameterId(i);
      if (motion.getParameterFadeInTime(id) >= 0) {
        ids.add(id.getString().s);
      }
    }
    return ids;
  }

  /**
   * 把「上一条动作留下、但新动作不会驱动」的参数复位。
   * 新动作自己会写的参数一律不碰，否则会出现部件飞走 / 图层错位。
   */
  public resetVariantParameters(): void {
    if (this._model == null) {
      return;
    }
    const keep = /^(ParamAngleX|ParamAngleY|ParamAngleZ|ParamBodyAngleX|ParamBodyAngleY|ParamBodyAngleZ|ParamEyeBallX|ParamEyeBallY|ParamBreath|ParamEyeLOpen|ParamEyeROpen|ParamMouthOpenY|ParamMouthForm|ParamCheek)$/;
    const driven = this._motionParamIds;

    if (this._baselineParams != null) {
      for (const p of this._baselineParams) {
        if (keep.test(p.name)) continue;
        if (driven != null && driven.has(p.name)) continue;
        this._model.setParameterValueByIndex(p.i, p.v);
      }
      return;
    }

    const count: number = this._model.getParameterCount();
    for (let i = 0; i < count; i++) {
      const name: string = this._model.getParameterId(i).getString().s;
      if (keep.test(name)) continue;
      if (driven != null && driven.has(name)) continue;
      this._model.setParameterValueByIndex(i, this._model.getParameterDefaultValue(i));
    }
  }
"""
if old_reset.search(text):
    text = old_reset.sub(new_reset, text, count=1)
    print("  resetVariantParameters 精准化: 完成")
else:
    print("  resetVariantParameters: !! 未找到")
    ok = False

with io.open(MODEL, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
