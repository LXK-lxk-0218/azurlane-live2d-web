"""重写 bindGestures：长按在按住期间触发、加 pointercancel 保护。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

new_block = """function bindGestures(): void {
  let downX = 0;
  let downY = 0;
  let downAt = 0;
  let dragging = false;
  let handledByLongPress = false;
  let longPressTimer = 0;

  const cancelLongPress = (): void => {
    if (longPressTimer) {
      window.clearTimeout(longPressTimer);
      longPressTimer = 0;
    }
  };

  window.addEventListener('pointerdown', (event) => {
    if (!(event.target instanceof HTMLCanvasElement)) return;
    downX = event.clientX;
    downY = event.clientY;
    downAt = performance.now();
    dragging = true;
    handledByLongPress = false;
    cancelLongPress();

    // 按住 600ms 不动，就直接触发特殊反应（不用等松手）
    longPressTimer = window.setTimeout(() => {
      longPressTimer = 0;
      if (!dragging) return;
      handledByLongPress = true;
      playReaction('touch_special');
    }, 600);
  });

  window.addEventListener('pointermove', (event) => {
    if (!dragging) return;
    const dx = event.clientX - downX;
    const dy = event.clientY - downY;
    if (Math.hypot(dx, dy) > 12) cancelLongPress();
    applyPartFeedback(dx, dy);
  });

  const finish = (): void => {
    cancelLongPress();
    dragging = false;
    releasePartFeedback();
  };

  window.addEventListener('pointerup', (event) => {
    if (!downAt) return;
    const dt = performance.now() - downAt;
    const dx = event.clientX - downX;
    const dy = event.clientY - downY;
    const dist = Math.hypot(dx, dy);
    downAt = 0;
    finish();

    if (handledByLongPress) return;

    // 快速横滑 → 主动台词动作
    if (dt < 800 && dist > 80 && Math.abs(dx) > Math.abs(dy) * 1.5) {
      playReaction(dx > 0 ? 'main_1' : 'main_2');
    }
  });

  window.addEventListener('pointercancel', () => {
    downAt = 0;
    finish();
  });
}"""

pattern = re.compile(r"function bindGestures\(\): void \{.*?\n\}", re.S)
if not pattern.search(text):
    print("!! 找不到 bindGestures")
    sys.exit(1)

text = pattern.sub(new_block, text, count=1)
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("bindGestures 已重写")
