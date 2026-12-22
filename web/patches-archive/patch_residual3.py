"""残影修复第三轮：在「新动作真正开始」的那一刻再复位一次，并加手动复位调试钩子。"""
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


# 1) Force 启动时立刻停掉旧动作（否则新动作几 MB 加载期间旧动作还在写参数）
sub(
    MODEL,
    """    // 启动任何新动作之前，先把部件透明度和变体参数复位，避免上一条动作的贴图残留遮挡
    this.resetPartOpacities();
    this._pendingParameterReset = true;""",
    """    // 启动任何新动作之前，先把部件透明度和变体参数复位，避免上一条动作的贴图残留遮挡
    if (priority == LAppDefine.PriorityForce) {
      // 新动作可能是几 MB 的 json，加载期间旧动作仍在写参数，这里先停掉它
      this._motionManager.stopAllMotions();
    }
    this.resetPartOpacities();
    this._pendingParameterReset = true;""",
    "Force 时停旧动作",
)

# 2) 真正开始播放前再复位一次
sub(
    MODEL,
    """    return this._motionManager.startMotionPriority(
      motion,
      autoDelete,
      priority
    );""",
    """    // 加载完成、真正开始播放的这一帧再复位一次（覆盖加载期间的写入）
    this.resetPartOpacities();
    this._pendingParameterReset = true;

    return this._motionManager.startMotionPriority(
      motion,
      autoDelete,
      priority
    );""",
    "开始前再复位",
)

# 3) 公开调试方法
sub(
    MODEL,
    "  private resetVariantParameters(): void {",
    "  public resetVariantParameters(): void {",
    "公开变体复位",
)

sub(
    MODEL,
    """  /**
   * 模型是否已完成加载（贴图、动作、物理都就绪）
   */""",
    """  /**
   * 手动复位（调试用）：部件透明度 + 变体参数
   */
  public debugResetAll(): void {
    this.resetPartOpacities();
    this.resetVariantParameters();
    LAppPal.printMessage('[APP]debug reset: parts + variant params');
  }

  /**
   * 模型是否已完成加载（贴图、动作、物理都就绪）
   */""",
    "调试方法",
)

# 4) 前端挂全局钩子
sub(
    SKINS,
    "  window.addEventListener('azuregravure:voice', onVoiceEvent);",
    """  (window as unknown as { __agReset?: () => void }).__agReset = () => {
    currentModel()?.debugResetAll();
  };

  window.addEventListener('azuregravure:voice', onVoiceEvent);""",
    "全局钩子",
)

sys.exit(0 if ok else 1)
