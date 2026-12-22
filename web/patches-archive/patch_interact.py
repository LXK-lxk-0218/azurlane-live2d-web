"""Add pointer look-at + idle random voice to skins.ts."""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

ok = True

block = '''/* ---------------- 视线跟随 & 待机台词 ---------------- */

let idleTimer = 0;
let idleVoiceEnabled = true;
let lastPointer = 0;

/** 鼠标位置换算成 [-1,1] 的视线偏移，直接复用 Demo 的拖拽参数 */
function lookAt(clientX: number, clientY: number): void {
  const manager = LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager();
  if (!manager) return;
  const nx = Math.max(-1, Math.min(1, (clientX / window.innerWidth) * 2 - 1));
  const ny = Math.max(-1, Math.min(1, -((clientY / window.innerHeight) * 2 - 1)));
  manager.onDrag(nx, ny);
}

function resetLook(): void {
  LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager()?.onDrag(0, 0);
}

function pickIdleVoice(): string {
  const files = currentEntry?.voiceFiles ?? [];
  const pool = files.filter((f) => !/^(main_|login|touch_)/.test(f));
  if (pool.length === 0) return '';
  return pool[Math.floor(Math.random() * pool.length)];
}

/** 隔一段时间（22–40s）自己说一句，像游戏里的秘书舰 */
function idleTalk(): void {
  if (idleVoiceEnabled && currentEntry && audio.paused) {
    const file = pickIdleVoice();
    if (file) playVoice(currentAsset, file);
  }
  scheduleIdleTalk();
}

function scheduleIdleTalk(): void {
  window.clearTimeout(idleTimer);
  idleTimer = window.setTimeout(idleTalk, 22000 + Math.random() * 18000);
}

/* ---------------- 启动 ---------------- */'''

if "function lookAt(" in text:
    print("look-at 已存在")
elif "/* ---------------- 启动 ---------------- */" in text:
    text = text.replace("/* ---------------- 启动 ---------------- */", block, 1)
    print("插入 look-at / idle 逻辑")
else:
    print("!! 找不到 启动 锚点")
    ok = False

# 在初始化里绑定鼠标与开关
anchor = "  window.addEventListener('azuregravure:voice', onVoiceEvent);"
addition = """  // 视线跟随鼠标（33ms 节流）
  window.addEventListener(
    'pointermove',
    (event) => {
      const now = performance.now();
      if (now - lastPointer < 33) return;
      lastPointer = now;
      lookAt(event.clientX, event.clientY);
    },
    { passive: true }
  );
  window.addEventListener('pointerleave', resetLook);

  const idleToggle = byId('idle-voice') as HTMLInputElement | null;
  idleToggle?.addEventListener('change', () => {
    idleVoiceEnabled = !!idleToggle.checked;
    if (idleVoiceEnabled) scheduleIdleTalk();
    else window.clearTimeout(idleTimer);
  });

  window.addEventListener('azuregravure:voice', onVoiceEvent);"""

if "pointermove" in text:
    print("指针绑定已存在")
elif anchor in text:
    text = text.replace(anchor, addition, 1)
    print("绑定 pointermove / idle 开关")
else:
    print("!! 找不到 voice 事件锚点")
    ok = False

# 切皮肤后重置待机计时
old_sel = "  renderMotions();\n  renderVoices();\n}"
new_sel = "  renderMotions();\n  renderVoices();\n  scheduleIdleTalk();\n}"
if old_sel in text:
    text = text.replace(old_sel, new_sel, 1)
    print("切皮肤重置待机计时")
else:
    print("!! 找不到 selectSkin 尾部")
    ok = False

# 初始化末尾启动计时
old_tail = "  handleEl?.classList.add('visible');\n  window.setTimeout(() => {"
if "scheduleIdleTalk();\n  handleEl?.classList.add('visible');" not in text and old_tail in text:
    text = text.replace(old_tail, "  scheduleIdleTalk();\n  handleEl?.classList.add('visible');\n  window.setTimeout(() => {", 1)
    print("启动待机计时")
else:
    print("启动计时已存在或锚点缺失")

# 任何语音/动作点击都推迟待机
for anchor2 in ("      if (target) playVoice(asset, target);",):
    if "scheduleIdleTalk();" not in text.split(anchor2)[-1][:80] if anchor2 in text else False:
        pass

if "      if (target) playVoice(asset, target);\n" in text:
    text = text.replace(
        "      if (target) playVoice(asset, target);\n",
        "      if (target) playVoice(asset, target);\n      scheduleIdleTalk();\n",
        1,
    )
    print("动作点击重置待机计时")

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
