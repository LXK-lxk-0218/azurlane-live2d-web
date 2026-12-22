"""待机语音：仅在长时间无操作且没有动作播放时才触发。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "IDLE_QUIET_MS" in text:
    print("已存在")
    sys.exit(0)

ok = True


def sub(old, new, label):
    global text, ok
    if new in text:
        print(f"  {label}: 已存在")
        return
    if old not in text:
        print(f"  {label}: !! 锚点缺失")
        ok = False
        return
    text = text.replace(old, new, 1)
    print(f"  {label}: 完成")


# 1) 状态：最后操作时间 + 动作占用到期时间
sub(
    "let idleTimer = 0;\nlet idleVoiceEnabled = true;",
    """let idleTimer = 0;
let idleVoiceEnabled = true;

/** 待机语音：至少静默这么久没操作才允许说话 */
const IDLE_QUIET_MS = 45000;
/** 最后一次用户操作的时间戳 */
let lastActionAt = performance.now();
/** 用户触发的动作预计结束时间（期间不插待机语音） */
let motionBusyUntil = 0;

function markAction(): void {
  lastActionAt = performance.now();
}

function markMotionBusy(ms: number): void {
  motionBusyUntil = Math.max(motionBusyUntil, performance.now() + ms);
}""",
    "状态变量",
)

# 2) 待机说话逻辑：加空闲与动作判断
sub(
    """/** 隔一段时间（22–40s）自己说一句，像游戏里的秘书舰 */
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
}""",
    """/**
 * 待机说话：只有「长时间没有操作」且「没有动作在播」时才开口，
 * 否则推迟 5 秒再看，避免动作播放期间突然插一句。
 */
function idleTalk(): void {
  const now = performance.now();
  const quiet = now - lastActionAt >= IDLE_QUIET_MS;
  const motionBusy = now < motionBusyUntil;

  if (!idleVoiceEnabled || !currentEntry || !audio.paused || !quiet || motionBusy) {
    scheduleIdleTalk(5000);
    return;
  }

  const file = pickIdleVoice();
  if (file) playVoice(currentAsset, file);
  scheduleIdleTalk();
}

function scheduleIdleTalk(delay?: number): void {
  window.clearTimeout(idleTimer);
  const wait = delay ?? 22000 + Math.random() * 18000;
  idleTimer = window.setTimeout(idleTalk, wait);
}""",
    "待机说话逻辑",
)

# 3) 动作按钮：标记占用 + 结束回调
sub(
    "      model?.startRandomMotion(group, 3 /* PriorityForce */);",
    """      markAction();
      markMotionBusy(15000);
      model?.startRandomMotion(group, 3 /* PriorityForce */, () => {
        motionBusyUntil = 0;
      });""",
    "动作按钮标记",
)

# 4) 触摸事件（热区/长按/滑动触发的动作）也算动作占用
sub(
    "  window.addEventListener('azuregravure:voice', onVoiceEvent);",
    """  window.addEventListener('azuregravure:voice', () => {
    markAction();
    markMotionBusy(12000);
  });
  window.addEventListener('azuregravure:voice', onVoiceEvent);""",
    "触摸动作标记",
)

# 5) 任何鼠标/键盘操作都算「操作过」
sub(
    "  window.addEventListener('pointerleave', resetLook);",
    """  window.addEventListener('pointerleave', resetLook);

  // 任何输入都视为「有操作」，待机语音要重新计时
  window.addEventListener('pointerdown', markAction, { passive: true });
  window.addEventListener('wheel', markAction, { passive: true });
  window.addEventListener('keydown', markAction);""",
    "输入事件标记",
)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
