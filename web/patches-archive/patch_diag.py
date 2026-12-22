"""增强诊断：?debugparts=1 时打印模型数量、动作状态、手臂部件透明度。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
MODEL = rf"{DEMO}\src\lappmodel.ts"
MANAGER = rf"{DEMO}\src\lapplive2dmanager.ts"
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


sub(
    MANAGER,
    "  public getCurrentModel(): LAppModel {",
    "  public getModelCount(): number {\n    return this._models.getSize();\n  }\n\n  public getCurrentModel(): LAppModel {",
    "模型数量接口",
)

sub(
    MODEL,
    """    console.log('[parts]', lines.join(' '));""",
    """    console.log(
      '[diag]',
      `motionFinished=${this._motionManager.isFinished()}`,
      'parts=' + lines.join(' ')
    );""",
    "诊断输出",
)

sub(
    SKINS,
    """  if (params.get('debugparts') === '1') {
    window.setInterval(() => {
      const model = currentModel();
      if (model && model.isReady && model.isReady()) {
        model.debugLogArmParts();
      }
    }, 2000);""",
    """  if (params.get('debugparts') === '1') {
    window.setInterval(() => {
      const manager = LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager();
      const model = currentModel();
      if (manager) {
        console.log('[scene]', `models=${manager.getModelCount()}`, `asset=${currentAsset}`);
      }
      if (model && model.isReady && model.isReady()) {
        model.debugLogArmParts();
      }
    }, 2000);""",
    "场景诊断",
)

sys.exit(0 if ok else 1)
