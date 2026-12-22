"""双击恢复全屏；缩放复位改到 Ctrl+双击，并更新提示文案。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
SKINS = rf"{DEMO}\src\skins.ts"
HTML = rf"{DEMO}\index.html"
ok = True


def sub(path, old, new, label, regex=False):
    global ok
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if new in text:
        print(f"  {label}: 已存在")
        return
    if regex:
        if not re.search(old, text, re.S):
            print(f"  {label}: !! 锚点缺失")
            ok = False
            return
        text = re.sub(old, lambda m: new, text, count=1, flags=re.S)
    else:
        if old not in text:
            print(f"  {label}: !! 锚点缺失")
            ok = False
            return
        text = text.replace(old, new, 1)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"  {label}: 完成")


# 1) 双击 = 全屏；Ctrl+双击 = 缩放复位
sub(
    SKINS,
    r"window\.addEventListener\('dblclick', \(\) => \{\r?\n    const view = LAppDelegate\.getInstance\(\)\.getMainSubdelegate\(\)\?\.getView\(\);\r?\n    view\?\.resetZoom\(\);\r?\n  \}\);",
    """window.addEventListener('dblclick', (event) => {
    // Ctrl+双击 = 缩放复位；普通双击 = 全屏切换
    if (event.ctrlKey) {
      const view = LAppDelegate.getInstance().getMainSubdelegate()?.getView();
      view?.resetZoom();
      toast('缩放已复位', 'hint');
      return;
    }
    if (document.fullscreenElement) {
      void document.exitFullscreen();
    } else {
      void document.documentElement.requestFullscreen().catch(() => {
        toast('浏览器不允许进入全屏', 'hint');
      });
    }
  });""",
    "双击全屏",
    regex=True,
)

# 2) 提示文案
sub(
    HTML,
    "<span>滚轮缩放 · 双击复位 · F 全屏</span>",
    "<span>滚轮缩放 · 双击全屏 · Ctrl+双击复位</span>",
    "抽屉提示",
)

sys.exit(0 if ok else 1)
