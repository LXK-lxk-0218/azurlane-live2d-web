"""修复：切动作时上一条动作残留的部位透明度导致贴图遮挡。

碧蓝航线的 motion3.json 里有 1377 个动作带 PartOpacity 曲线（换装/特效部件切换），
框架会把部件透明度跨动作保存下来，于是「动作 A 显示出的部件」在新动作里不会自动隐藏。
做法：模型加载完成时快照一份部件透明度，每次启动新动作前恢复。
"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\lappmodel.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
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


# 1) 加载完成时快照部件透明度
sub(
    """          if (this._textureCount >= textureCount) {
            // ロード完了
            this._state = LoadStep.CompleteSetup;
          }""",
    """          if (this._textureCount >= textureCount) {
            // ロード完了
            this._state = LoadStep.CompleteSetup;
            // 这个瞬间的部件透明度就是默认外观，记下来用于跨动作复位
            this.capturePartDefaults();
          }""",
    "加载完成快照",
)

# 2) 快照与复位方法
sub(
    "  /**\n   * 模型是否已完成加载（贴图、动作、物理都就绪）\n   */",
    """  /**
   * 记录当前部件透明度（模型刚加载完时的默认外观）
   */
  private capturePartDefaults(): void {
    if (this._model == null) {
      return;
    }
    const count: number = this._model.getPartCount();
    const defaults: number[] = new Array<number>(count);
    for (let i = 0; i < count; i++) {
      defaults[i] = this._model.getPartOpacityByIndex(i);
    }
    this._partDefaults = defaults;
  }

  /**
   * 把部件透明度恢复成默认外观。
   * 不这么做的话，带 PartOpacity 曲线的动作会把某些部件「留」在可见状态，
   * 切到下一个动作时就出现旧贴图叠在新贴图上的问题。
   */
  public resetPartOpacities(): void {
    if (this._model == null || this._partDefaults == null) {
      return;
    }
    const count = Math.min(this._partDefaults.length, this._model.getPartCount());
    for (let i = 0; i < count; i++) {
      this._model.setPartOpacityByIndex(i, this._partDefaults[i]);
    }
  }

  /**
   * 模型是否已完成加载（贴图、动作、物理都就绪）
   */""",
    "快照/复位方法",
)

# 3) 每次启动动作前复位
sub(
    """  ): CubismMotionQueueEntryHandle {
    if (priority == LAppDefine.PriorityForce) {
      this._motionManager.setReservePriority(priority);""",
    """  ): CubismMotionQueueEntryHandle {
    // 启动任何新动作之前，先把部件透明度复位，避免上一条动作的贴图残留遮挡
    this.resetPartOpacities();

    if (priority == LAppDefine.PriorityForce) {
      this._motionManager.setReservePriority(priority);""",
    "启动前复位",
)

# 4) 字段
sub(
    "  private _anchorY: Map<string, number> | null = null;",
    "  private _anchorY: Map<string, number> | null = null;\n\n  private _partDefaults: number[] | null = null;",
    "字段",
)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
