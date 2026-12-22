"""修复：切皮肤时等模型加载完成再播 login 语音，避免声音先于画面。"""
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


sub(
    MODEL,
    "  /**\n   * 任意部位的命中检测",
    """  /**
   * 模型是否已完成加载（贴图、动作、物理都就绪）
   */
  public isReady(): boolean {
    return this._state === LoadStep.CompleteSetup && this._initialized;
  }

  /**
   * 任意部位的命中检测""",
    "isReady",
)

sub(
    SKINS,
    "  if (hasVoice(entry, 'login.ogg')) playVoice(entry.asset, 'login.ogg');",
    "  if (hasVoice(entry, 'login.ogg')) playLoginWhenReady(entry.asset);",
    "切换改等待",
)

sub(
    SKINS,
    "function selectSkin(index: number): void {",
    """/** 等模型真正加载完成再播 login，避免声音先响、模型后出现 */
function playLoginWhenReady(asset: string, attempt = 0): void {
  const model = currentModel();
  if (model && model.isReady && model.isReady()) {
    if (currentAsset === asset && hasVoice(currentEntry, 'login.ogg')) {
      playVoice(asset, 'login.ogg');
    }
    return;
  }
  if (attempt < 50) {
    window.setTimeout(() => playLoginWhenReady(asset, attempt + 1), 120);
  }
}

function selectSkin(index: number): void {""",
    "等待函数",
)

sys.exit(0 if ok else 1)
