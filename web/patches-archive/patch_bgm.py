"""通透背景 + BGM 按钮接线。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src"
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
    rf"{DEMO}\lappsubdelegate.ts",
    "gl.clearColor(0.0, 0.0, 0.0, 1.0);",
    "gl.clearColor(0.0, 0.0, 0.0, 0.0); // 透明清屏，露出 CSS 背景",
    "透明背景",
)

skins = rf"{DEMO}\skins.ts"
sub(
    skins,
    "import type { LAppModel } from './lappmodel';",
    "import type { LAppModel } from './lappmodel';\nimport { toggleBgm } from './bgm';",
    "导入 bgm",
)

sub(
    skins,
    "  const randomBtn = byId('random-btn');",
    """  const randomBtn = byId('random-btn');
  const bgmBtn = byId('bgm-btn');
  bgmBtn?.addEventListener('click', () => {
    void toggleBgm().then((mode) => {
      if (!bgmBtn) return;
      bgmBtn.textContent = mode === 'off' ? 'BGM' : mode === 'file' ? 'BGM ♪' : 'BGM ~';
      bgmBtn.style.color = mode === 'off' ? '' : 'var(--accent)';
    });
  });""",
    "BGM 按钮",
)

sys.exit(0 if ok else 1)
