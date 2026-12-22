"""滚轮缩放 + 双击复位；全屏改到 F 键。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
VIEW = rf"{DEMO}\src\lappview.ts"
SUB = rf"{DEMO}\src\lappsubdelegate.ts"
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
    VIEW,
    "    this._viewMatrix.scale(LAppDefine.ViewScale, LAppDefine.ViewScale);",
    "    this._viewMatrix.scale(\n      LAppDefine.ViewScale * this._zoom,\n      LAppDefine.ViewScale * this._zoom\n    );",
    "矩阵应用 zoom",
)

sub(
    VIEW,
    "  /**\n   * 解放する\n   */\n  public release(): void {",
    """  /**
   * 缩放（1.0 = 默认，滚轮控制）
   */
  public setZoom(zoom: number): void {
    const clamped = Math.max(0.6, Math.min(3.5, zoom));
    if (Math.abs(clamped - this._zoom) < 0.001) {
      return;
    }
    this._zoom = clamped;
    this.initialize(this._subdelegate);
  }

  public getZoom(): number {
    return this._zoom;
  }

  public resetZoom(): void {
    this.setZoom(1.0);
  }

  /**
   * 解放する
   */
  public release(): void {""",
    "setZoom API",
)

sub(
    VIEW,
    "  private _subdelegate: LAppSubdelegate;",
    "  private _subdelegate: LAppSubdelegate;\n\n  private _zoom = 1.0;",
    "zoom 字段",
)

sub(
    SUB,
    "  public getTextureManager(): LAppTextureManager {",
    "  public getView(): LAppView {\n    return this._view;\n  }\n\n  public getTextureManager(): LAppTextureManager {",
    "getView",
)

# 前端：滚轮缩放、双击复位、F 全屏
sub(
    SKINS,
    "  // 双击画面全屏\n  window.addEventListener('dblclick', () => {\n    if (document.fullscreenElement) {\n      void document.exitFullscreen();\n    } else {\n      void document.documentElement.requestFullscreen().catch(() => {\n        /* 浏览器不允许时忽略 */\n      });\n    }\n  });",
    """  // 滚轮缩放：以指针位置为中心不方便做，这里按视图中心缩放
  window.addEventListener(
    'wheel',
    (event) => {
      if (!(event.target instanceof HTMLCanvasElement)) return;
      event.preventDefault();
      const view = LAppDelegate.getInstance().getMainSubdelegate()?.getView();
      if (!view) return;
      const factor = event.deltaY < 0 ? 1.12 : 1 / 1.12;
      view.setZoom(view.getZoom() * factor);
    },
    { passive: false }
  );

  // 双击复位缩放（全屏改到 F 键）
  window.addEventListener('dblclick', () => {
    const view = LAppDelegate.getInstance().getMainSubdelegate()?.getView();
    view?.resetZoom();
  });

  window.addEventListener('keydown', (event) => {
    if (event.key === 'f' || event.key === 'F') {
      if (document.fullscreenElement) {
        void document.exitFullscreen();
      } else {
        void document.documentElement.requestFullscreen().catch(() => {
          /* 浏览器不允许时忽略 */
        });
      }
    }
  });""",
    "滚轮/双击/F",
)

sys.exit(0 if ok else 1)
