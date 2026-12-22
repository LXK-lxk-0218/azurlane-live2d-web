"""右键显示可触发部位（扫描出的三条高度带）。"""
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


# 1) 覆盖层 DOM + 样式
sub(
    HTML,
    '  <div id="bubble"></div>',
    '  <div id="hotzone-layer"></div>\n  <div id="bubble"></div>',
    "覆盖层元素",
)

sub(
    HTML,
    "    #bubble {",
    """    #hotzone-layer {
      position: fixed;
      inset: 0;
      z-index: 8;
      pointer-events: none;
      display: none;
    }
    #hotzone-layer.on { display: block; }
    #hotzone-layer .band {
      position: absolute;
      left: 0;
      right: 0;
      border-top: 1px dashed rgba(255, 255, 255, 0.35);
      border-bottom: 1px dashed rgba(255, 255, 255, 0.35);
    }
    #hotzone-layer .band span {
      position: absolute;
      left: 16px;
      top: 6px;
      font-size: 11px;
      padding: 2px 8px;
      border-radius: 999px;
      background: rgba(11, 13, 18, 0.75);
      border: 1px solid rgba(255, 255, 255, 0.15);
      color: #e6e8ee;
      white-space: nowrap;
    }
    #hotzone-layer .band.head { background: rgba(106, 166, 255, 0.13); }
    #hotzone-layer .band.chest { background: rgba(255, 208, 94, 0.13); }
    #hotzone-layer .band.body { background: rgba(126, 224, 160, 0.12); }
    #hotzone-layer .legend {
      position: absolute;
      left: 50%;
      bottom: 24px;
      transform: translateX(-50%);
      font-size: 11px;
      color: #8b90a0;
      background: rgba(11, 13, 18, 0.75);
      border: 1px solid rgba(255, 255, 255, 0.1);
      border-radius: 999px;
      padding: 4px 12px;
    }

    #bubble {""",
    "覆盖层样式",
)

# 2) 逻辑
sub(
    SKINS,
    "function bindGestures(): void {",
    """let hotzoneOn = false;

/** 右键：扫描画布，标出头部 / 胸部 / 身体三段可触发区域 */
function toggleHotzones(): void {
  const layer = document.getElementById('hotzone-layer');
  const canvas = document.querySelector('canvas');
  const view = LAppDelegate.getInstance().getMainSubdelegate()?.getView();
  const model = currentModel();
  if (!layer || !canvas || !view || !model) return;

  if (hotzoneOn) {
    hotzoneOn = false;
    layer.innerHTML = '';
    layer.classList.remove('on');
    return;
  }

  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  const zones: Record<string, { top: number; bottom: number }> = {};
  const columns = [0.5, 0.42, 0.58, 0.33, 0.67];

  for (let y = 0; y < rect.height; y += 4) {
    const viewY = view.transformViewY((rect.top + y) * dpr);
    let zone = '';
    for (const ratio of columns) {
      const viewX = view.transformViewX((rect.left + rect.width * ratio) * dpr);
      const parts = model.hitTestParts(viewX, viewY);
      if (parts.zone) {
        zone = parts.zone;
        break;
      }
    }
    if (!zone) continue;
    const band = zones[zone] ?? (zones[zone] = { top: y, bottom: y });
    band.top = Math.min(band.top, y);
    band.bottom = Math.max(band.bottom, y);
  }

  const names = Object.keys(zones);
  if (names.length === 0) {
    toast('这一帧没扫到可触发区域，稍后再试', 'hint');
    return;
  }

  const labels: Record<string, string> = {
    head: '头部 → touch_head',
    chest: '胸部 → touch_special',
    body: '身体 → touch_body',
  };

  layer.innerHTML = '';
  names.forEach((zone) => {
    const band = zones[zone];
    const div = document.createElement('div');
    div.className = `band ${zone}`;
    div.style.top = `${band.top}px`;
    div.style.height = `${band.bottom - band.top + 4}px`;
    const tip = document.createElement('span');
    tip.textContent = labels[zone] ?? zone;
    div.appendChild(tip);
    layer.appendChild(div);
  });

  const legend = document.createElement('div');
  legend.className = 'legend';
  legend.textContent = '可触发区域 · 右键关闭';
  layer.appendChild(legend);
  layer.classList.add('on');
  hotzoneOn = true;
}

function bindGestures(): void {""",
    "扫描与渲染",
)

sub(
    SKINS,
    "  window.addEventListener('azuregravure:voice', onVoiceEvent);\n  bindGestures();",
    """  window.addEventListener('azuregravure:voice', onVoiceEvent);
  bindGestures();

  const hotzoneCanvas = document.querySelector('canvas');
  hotzoneCanvas?.addEventListener('contextmenu', (event) => {
    event.preventDefault();
    toggleHotzones();
  });""",
    "右键绑定",
)

# 切皮肤时清掉覆盖层
sub(
    SKINS,
    "  // 切皮肤的第一件事：立刻掐掉上一个角色的语音\n  stopVoice();",
    "  // 切皮肤的第一件事：立刻掐掉上一个角色的语音\n  stopVoice();\n  if (hotzoneOn) toggleHotzones();",
    "切换时清理",
)

sys.exit(0 if ok else 1)
