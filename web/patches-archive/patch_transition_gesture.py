"""换装转场 + 长按/滑动手势。"""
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
    "    #bubble {",
    """    #transition {
      position: fixed;
      inset: 0;
      background: #0b0d12;
      opacity: 0;
      pointer-events: none;
      z-index: 15;
      transition: opacity 0.22s ease;
    }
    #transition.covering { opacity: 1; transition: none; }

    #bubble {""",
    "转场样式",
)

sub(HTML, '  <div id="bubble"></div>', '  <div id="transition"></div>\n  <div id="bubble"></div>', "转场元素")

sub(
    SKINS,
    "function selectSkin(index: number): void {",
    """function flashTransition(): void {
  const layer = document.getElementById('transition');
  if (!layer) return;
  layer.classList.add('covering');
  requestAnimationFrame(() => {
    requestAnimationFrame(() => layer.classList.remove('covering'));
  });
}

/** 长按 / 滑动触发的反应 */
function playReaction(group: string): void {
  const model = currentModel();
  if (!model) return;
  model.startRandomMotion(group, 3 /* PriorityForce */);

  const bound = boundFor(currentAsset, group);
  const fallback = `${group}.ogg`;
  const file =
    bound && currentEntry && hasVoice(currentEntry, bound)
      ? bound
      : currentEntry && hasVoice(currentEntry, fallback)
        ? fallback
        : '';
  if (file) playVoice(currentAsset, file);
  scheduleIdleTalk();
}

function bindGestures(): void {
  let downX = 0;
  let downY = 0;
  let downAt = 0;

  window.addEventListener('pointerdown', (event) => {
    if (!(event.target instanceof HTMLCanvasElement)) return;
    downX = event.clientX;
    downY = event.clientY;
    downAt = performance.now();
  });

  window.addEventListener('pointerup', (event) => {
    if (!(event.target instanceof HTMLCanvasElement)) return;
    if (!downAt) return;

    const dt = performance.now() - downAt;
    const dx = event.clientX - downX;
    const dy = event.clientY - downY;
    const dist = Math.hypot(dx, dy);
    downAt = 0;

    // 长按 600ms 且没怎么动 → 特殊反应
    if (dt > 600 && dist < 12) {
      playReaction('touch_special');
      return;
    }

    // 快速横滑 → 换成对应的主动台词动作
    if (dt < 800 && dist > 80 && Math.abs(dx) > Math.abs(dy) * 1.5) {
      playReaction(dx > 0 ? 'main_1' : 'main_2');
    }
  });
}

function selectSkin(index: number): void {""",
    "转场 + 手势函数",
)

sub(
    SKINS,
    "  // 切皮肤的第一件事：立刻掐掉上一个角色的语音\n  stopVoice();",
    "  // 切皮肤的第一件事：立刻掐掉上一个角色的语音\n  stopVoice();\n  flashTransition();",
    "切皮肤时闪一下",
)

sub(SKINS, "  window.addEventListener('azuregravure:voice', onVoiceEvent);", "  window.addEventListener('azuregravure:voice', onVoiceEvent);\n  bindGestures();", "绑动手势")

sys.exit(0 if ok else 1)
