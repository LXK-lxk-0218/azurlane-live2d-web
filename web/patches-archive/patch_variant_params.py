"""修复残影：动作切换时把「变体参数」复位到默认值。

ougen_8（欧根亲王 Final Lap）这类皮肤用大量匿名参数（Param23 / Param158 / Param338…）
控制不同服装/差分部件的显隐；这些参数会跨动作保留，于是 idle2 的部件在 idle8 里不消失。
参数必须复位在 update() 内部（loadParameters 之后、motion 更新之前），否则会被下一帧覆盖。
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


# 1) 字段
sub(
    "  private _partDefaults: number[] | null = null;",
    "  private _partDefaults: number[] | null = null;\n\n  private _pendingParameterReset = false;",
    "字段",
)

# 2) 复位方法（放在 resetPartOpacities 之后）
sub(
    """  /**
   * 模型是否已完成加载（贴图、动作、物理都就绪）
   */""",
    """  /**
   * 把「变体参数」复位到默认值。
   * 碧蓝航线很多皮肤用匿名参数（ParamNNN）切换服饰/差分部件，这些参数会跨动作保留，
   * 不复位的话旧部件的位移会留着，看起来就是上一动作的贴图叠在新动作上。
   * 视线/呼吸/眨眼/口型这些每帧都会被重算的参数保持不动，避免脸上抽动。
   */
  private resetVariantParameters(): void {
    if (this._model == null) {
      return;
    }
    const keep = /^(ParamAngleX|ParamAngleY|ParamAngleZ|ParamBodyAngleX|ParamBodyAngleY|ParamBodyAngleZ|ParamEyeBallX|ParamEyeBallY|ParamBreath|ParamEyeLOpen|ParamEyeROpen|ParamMouthOpenY|ParamMouthForm|ParamCheek)$/;
    const count: number = this._model.getParameterCount();
    for (let i = 0; i < count; i++) {
      const name: string = this._model.getParameterId(i).getString().s;
      if (keep.test(name)) {
        continue;
      }
      this._model.setParameterValueByIndex(
        i,
        this._model.getParameterDefaultValue(i)
      );
    }
  }

  /**
   * 模型是否已完成加载（贴图、动作、物理都就绪）
   */""",
    "变体参数复位方法",
)

# 3) startMotion 里挂起一次复位
sub(
    """    // 启动任何新动作之前，先把部件透明度复位，避免上一条动作的贴图残留遮挡
    this.resetPartOpacities();""",
    """    // 启动任何新动作之前，先把部件透明度和变体参数复位，避免上一条动作的贴图残留遮挡
    this.resetPartOpacities();
    this._pendingParameterReset = true;""",
    "startMotion 挂起复位",
)

# 4) update 里在 loadParameters 之后执行
sub(
    """    this._model.loadParameters(); // 前回セーブされた状態をロード""",
    """    this._model.loadParameters(); // 前回セーブされた状態をロード

    // 必须在 loadParameters 之后：否则复位值会被上一帧保存的参数覆盖
    if (this._pendingParameterReset) {
      this._pendingParameterReset = false;
      this.resetVariantParameters();
    }""",
    "update 内复位",
)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
