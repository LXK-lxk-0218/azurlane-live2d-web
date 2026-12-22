"""加一个排查开关：?nofix=1 关闭我们加的两处复位，用来判断「模型错误」是否由它引起。"""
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


# 1) 开关函数
sub(
    MODEL,
    "  private _partDefaults: number[] | null = null;",
    """  private _partDefaults: number[] | null = null;

  /** 排查开关：URL 带 ?nofix=1 时关闭残影修复，用于判断是否由修复引起 */
  private static fixesEnabled(): boolean {
    return (window as unknown as { __agNoFix?: boolean }).__agNoFix !== true;
  }""",
    "开关函数",
)

# 2) 部件复位加守卫
sub(
    MODEL,
    """  public resetPartOpacities(): void {
    if (this._model == null || this._partDefaults == null) {
      return;
    }""",
    """  public resetPartOpacities(): void {
    if (!LAppModel.fixesEnabled()) {
      return;
    }
    if (this._model == null || this._partDefaults == null) {
      return;
    }""",
    "部件复位守卫",
)

# 3) update 内复位加守卫
sub(
    MODEL,
    """    if (this._pendingParameterReset) {
      this._pendingParameterReset = false;
      this.resetVariantParameters();
    }""",
    """    if (this._pendingParameterReset) {
      this._pendingParameterReset = false;
      if (LAppModel.fixesEnabled()) {
        this.resetVariantParameters();
      }
    }""",
    "参数复位守卫",
)

# 4) startMotion 里的停止旧动作也加守卫
sub(
    MODEL,
    """    if (priority == LAppDefine.PriorityForce) {
      // 新动作可能是几 MB 的 json，加载期间旧动作仍在写参数，这里先停掉它
      this._motionManager.stopAllMotions();
    }""",
    """    if (priority == LAppDefine.PriorityForce && LAppModel.fixesEnabled()) {
      // 新动作可能是几 MB 的 json，加载期间旧动作仍在写参数，这里先停掉它
      this._motionManager.stopAllMotions();
    }""",
    "停止旧动作守卫",
)

# 5) 前端读取 ?nofix=1
sub(
    SKINS,
    "export async function initSkinPicker(): Promise<void> {",
    """export async function initSkinPicker(): Promise<void> {
  // 排查用：?nofix=1 关闭残影修复相关逻辑
  if (new URL(location.href).searchParams.get('nofix') === '1') {
    (window as unknown as { __agNoFix?: boolean }).__agNoFix = true;
    console.warn('[skins] nofix=1：已关闭残影修复逻辑');
  }
""",
    "读取参数",
)

sys.exit(0 if ok else 1)
