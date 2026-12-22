"""Wire the speech bubble + language switch into skins.ts."""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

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


sub(
    "const audio = new Audio();",
    """const audio = new Audio();

let bubbleEl: HTMLElement | null = null;
let bubbleTimer = 0;
let textLang: 'zh' | 'ja' | 'off' = 'zh';
let voiceTexts: Record<string, Record<string, { ja?: string; zh?: string }>> = {};""",
    "状态变量",
)

sub(
    "function stopVoice(): void {\n  audio.pause();",
    """function hideBubble(): void {
  window.clearTimeout(bubbleTimer);
  bubbleEl?.classList.remove('visible');
}

/** 播放语音时把对应台词浮在画面底部 */
function showBubble(asset: string, file: string): void {
  if (!bubbleEl || textLang === 'off') return;
  const stem = file.replace(/\\.(ogg|wav|mp3)$/i, '');
  const entry = voiceTexts[asset]?.[stem];
  const content =
    (textLang === 'zh' ? entry?.zh : entry?.ja) ?? entry?.zh ?? entry?.ja ?? '';
  if (!content) {
    hideBubble();
    return;
  }

  bubbleEl.textContent = content;
  bubbleEl.classList.add('visible');
  window.clearTimeout(bubbleTimer);
  bubbleTimer = window.setTimeout(hideBubble, Math.min(9000, 2600 + content.length * 110));
}

function stopVoice(): void {
  hideBubble();
  audio.pause();""",
    "气泡函数 + stopVoice 隐藏",
)

sub(
    "  audio.play().catch(() => {\n    /* 自动播放策略 / 文件缺失都静默 */\n  });\n}",
    "  audio.play().catch(() => {\n    /* 自动播放策略 / 文件缺失都静默 */\n  });\n  showBubble(asset, file);\n}",
    "playVoice 显示气泡",
)

sub(
    "  toastEl = byId('error-toast');",
    """  toastEl = byId('error-toast');
  bubbleEl = byId('bubble');

  const textSelect = byId('text-lang') as HTMLSelectElement | null;
  textSelect?.addEventListener('change', () => {
    textLang = textSelect.value as 'zh' | 'ja' | 'off';
    if (textLang === 'off') hideBubble();
  });""",
    "初始化气泡元素与语言开关",
)

sub(
    "  LAppDefine.ModelDir.length = 0;",
    """  try {
    const textResponse = await fetch('/voice-texts.json', { cache: 'no-store' });
    voiceTexts = (await textResponse.json()) as typeof voiceTexts;
  } catch {
    voiceTexts = {};
  }

  LAppDefine.ModelDir.length = 0;""",
    "加载台词数据",
)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
