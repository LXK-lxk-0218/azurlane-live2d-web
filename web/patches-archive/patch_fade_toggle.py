"""动作淡化开关：抽屉里加「动作淡化」勾选框（默认开，0.4s）。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
HTML = rf"{DEMO}\index.html"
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
    HTML,
    '<label class="mini-toggle"><input id="follow-drag" type="checkbox">仅拖拽跟随</label>',
    '<label class="mini-toggle"><input id="follow-drag" type="checkbox">仅拖拽跟随</label>\n'
    '        <label class="mini-toggle"><input id="motion-fade" type="checkbox" checked>动作淡化</label>',
    "淡化开关",
)

sub(
    SKINS,
    "let zhNames = window.localStorage.getItem('azuregravure.zhNames') !== 'off';",
    """let zhNames = window.localStorage.getItem('azuregravure.zhNames') !== 'off';
let motionFadeSeconds = window.localStorage.getItem('azuregravure.motionFade') === 'off' ? 0 : 0.4;""",
    "淡化状态",
)

sub(
    SKINS,
    "  const partToggle = byId('part-feedback') as HTMLInputElement | null;",
    """  const fadeToggle = byId('motion-fade') as HTMLInputElement | null;
  if (fadeToggle) {
    fadeToggle.checked = motionFadeSeconds > 0;
    fadeToggle.addEventListener('change', () => {
      motionFadeSeconds = fadeToggle.checked ? 0.4 : 0;
      window.localStorage.setItem('azuregravure.motionFade', fadeToggle.checked ? 'on' : 'off');
      currentModel()?.setMotionFade(motionFadeSeconds);
    });
  }

  const partToggle = byId('part-feedback') as HTMLInputElement | null;""",
    "淡化接线",
)

sub(
    SKINS,
  "    ensureExpressions(model);\n  }",
    "    ensureExpressions(model);\n  }\n  model?.setMotionFade(motionFadeSeconds);",
    "加载时应用淡化",
)

sys.exit(0 if ok else 1)
