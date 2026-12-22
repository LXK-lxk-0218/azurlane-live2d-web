"""抽屉/列表区域的操作不再影响模型：
1. lappdelegate 的 document 级指针事件加 canvas 命中判断（点抽屉背景、列表空白不再触发触摸/拖拽）
2. 视线跟随只在指针位于画布上时生效
"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
DELEGATE = rf"{DEMO}\src\lappdelegate.ts"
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


guard = """    // 只有画布上的操作才交给模型；抽屉、列表背景等 UI 区域的点击/拖拽一律忽略
    if (!(e.target instanceof HTMLCanvasElement)) {
      return;
    }

"""

for name, handler in (
    ("onPointerBegan", "ite.ptr().onPointBegan(e.pageX, e.pageY);"),
    ("onPointerMoved", "ite.ptr().onPointMoved(e.pageX, e.pageY);"),
    ("onPointerEnded", "ite.ptr().onPointEnded(e.pageX, e.pageY);"),
    ("onPointerCancel", "ite.ptr().onTouchCancel(e.pageX, e.pageY);"),
):
    sub(
        DELEGATE,
        f"  private {name}(e: PointerEvent): void {{\n    for (",
        f"  private {name}(e: PointerEvent): void {{\n{guard}    for (",
        name,
    )

sub(
    SKINS,
    """    (event) => {
      const now = performance.now();
      if (now - lastPointer < 33) return;
      lastPointer = now;
      lookAt(event.clientX, event.clientY);
    },""",
    """    (event) => {
      // 指针在抽屉/列表等 UI 上时不做视线跟随
      if (!(event.target instanceof HTMLCanvasElement)) return;
      const now = performance.now();
      if (now - lastPointer < 33) return;
      lastPointer = now;
      lookAt(event.clientX, event.clientY);
    },""",
    "视线跟随加画布判断",
)

sys.exit(0 if ok else 1)
