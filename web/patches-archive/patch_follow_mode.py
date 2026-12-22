"""跟随方式开关：悬停（默认）或仅拖拽时跟随，贴近游戏手感。"""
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
    '<label class="mini-toggle"><input id="part-feedback" type="checkbox" checked>拖动形变</label>',
    '<label class="mini-toggle"><input id="part-feedback" type="checkbox" checked>拖动形变</label>\n'
    '        <label class="mini-toggle"><input id="follow-drag" type="checkbox">仅拖拽跟随</label>',
    "开关",
)

sub(
    SKINS,
    "let gyroEnabled = false;",
    "let gyroEnabled = false;\nlet followOnlyOnDrag = false;\nlet pointerIsDown = false;",
    "状态变量",
)

sub(
    SKINS,
    "function lookAt(clientX: number, clientY: number): void {\n  if (gyroEnabled) return; // 陀螺仪接管时忽略鼠标",
    "function lookAt(clientX: number, clientY: number): void {\n  if (gyroEnabled) return; // 陀螺仪接管时忽略鼠标\n  if (followOnlyOnDrag && !pointerIsDown) return; // 仅拖拽模式",
    "跟随条件",
)

sub(
    SKINS,
    "    downAt = performance.now();\n    dragging = true;\n    handledByLongPress = false;",
    "    downAt = performance.now();\n    dragging = true;\n    pointerIsDown = true;\n    handledByLongPress = false;",
    "按下标记",
)

sub(
    SKINS,
    "  const finish = (): void => {\n    cancelLongPress();\n    dragging = false;\n    releasePartFeedback();\n  };",
    "  const finish = (): void => {\n    cancelLongPress();\n    dragging = false;\n    pointerIsDown = false;\n    releasePartFeedback();\n  };",
    "松开标记",
)

sub(
    SKINS,
    "  const partToggle = byId('part-feedback') as HTMLInputElement | null;",
    """  const followDragToggle = byId('follow-drag') as HTMLInputElement | null;
  followDragToggle?.addEventListener('change', () => {
    followOnlyOnDrag = !!followDragToggle.checked;
    if (!followOnlyOnDrag) resetLook();
  });

  const partToggle = byId('part-feedback') as HTMLInputElement | null;""",
    "开关接线",
)

sys.exit(0 if ok else 1)
