"""Patch the Cubism Web demo into an Azure Lane skin viewer.

Edits (idempotent, exact-match):
  lappdefine.ts        resources root -> /AzurLaneLive2D/Live2D/, motion groups,
                       hit areas, empty model list filled at runtime
  lapplive2dmanager.ts changeScene -> public, nextScene uses ModelDir.length
  lappsubdelegate.ts   expose the Live2D manager
  lappdelegate.ts      expose subdelegate[0]'s manager
  main.ts              boot the skin picker after the app starts
"""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src"


def patch(name, old, new, count=1):
    path = os.path.join(DEMO, name)
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if new in text:
        print(f"  {name}: already patched")
        return True
    if old not in text:
        print(f"  {name}: PATTERN NOT FOUND")
        return False
    text = text.replace(old, new, count)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"  {name}: patched")
    return True


ok = True
ok &= patch(
    "lappdefine.ts",
    "export const ResourcesPath = '../../Resources/';",
    "export const ResourcesPath = '/AzurLaneLive2D/Live2D/';",
)
ok &= patch(
    "lappdefine.ts",
    "export const MotionGroupIdle = 'Idle'; // アイドリング",
    "export const MotionGroupIdle = 'idle'; // アイドリング",
)
ok &= patch(
    "lappdefine.ts",
    "export const MotionGroupTapBody = 'TapBody'; // 体をタップしたとき",
    "export const MotionGroupTapBody = 'touch_body'; // 体をタップしたとき",
)
ok &= patch(
    "lappdefine.ts",
    "export const HitAreaNameHead = 'Head';",
    "export const HitAreaNameHead = 'TouchHead';",
)
ok &= patch(
    "lappdefine.ts",
    "export const HitAreaNameBody = 'Body';",
    "export const HitAreaNameBody = 'TouchBody';",
)

# モデル一覧は実行時に埋める
old_dir = """export const ModelDir: string[] = [
  'Haru',
  'Hiyori',
  'Mark',
  'Natori',
  'Rice',
  'Mao',
  'Wanko'
];"""
new_dir = """export const ModelDir: string[] = [];"""
ok &= patch("lappdefine.ts", old_dir, new_dir)

ok &= patch(
    "lapplive2dmanager.ts",
    "  private changeScene(index: number): void {",
    "  public changeScene(index: number): void {",
)
ok &= patch(
    "lapplive2dmanager.ts",
    "    const no: number = (this._sceneIndex + 1) % LAppDefine.ModelDirSize;",
    "    const no: number =\n      (this._sceneIndex + 1) % Math.max(LAppDefine.ModelDir.length, 1);",
)

ok &= patch(
    "lappsubdelegate.ts",
    "  public getTextureManager(): LAppTextureManager {",
    "  public getLive2DManager(): LAppLive2DManager {\n    return this._live2dManager;\n  }\n\n  public getTextureManager(): LAppTextureManager {",
)

ok &= patch(
    "lappdelegate.ts",
    "  public static releaseInstance(): void {",
    """  /**
   * 単一キャンバス運用なので先頭の Subdelegate を返す
   */
  public getMainSubdelegate(): LAppSubdelegate {
    return this._subdelegates.at(0);
  }

  public static releaseInstance(): void {""",
)

ok &= patch(
    "main.ts",
    "    LAppDelegate.getInstance().run();",
    "    LAppDelegate.getInstance().run();\n    void import('./skins').then((m) => m.initSkinPicker());",
)

print("all patched" if ok else "SOME PATCHES FAILED")
sys.exit(0 if ok else 1)
