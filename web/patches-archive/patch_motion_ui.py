"""Add the motion button bar to skins.ts and style it."""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"


def edit(path, old, new, label):
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if new in text:
        print(f"  {label}: 已存在")
        return True
    if old not in text:
        print(f"  {label}: !! 找不到锚点")
        return False
    text = text.replace(old, new, 1)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"  {label}: 完成")
    return True


skins = os.path.join(DEMO, r"src\skins.ts")
html = os.path.join(DEMO, "index.html")

ok = True

ok &= edit(
    skins,
    "import { LAppDelegate } from './lappdelegate';",
    "import { LAppDelegate } from './lappdelegate';\nimport type { LAppModel } from './lappmodel';",
    "skins.ts import LAppModel",
)

motion_block = """
function currentModel(): LAppModel | undefined {
  const manager = LAppDelegate.getInstance().getMainSubdelegate()?.getLive2DManager();
  return manager?.getCurrentModel() as LAppModel | undefined;
}

function renderMotions(attempt = 0): void {
  const bar = document.getElementById('motion-bar');
  if (!bar) return;

  const model = currentModel();
  const groups = model?.getMotionGroups?.() ?? [];
  if (groups.length === 0) {
    // 模型还在异步加载，稍后重试几次
    if (attempt < 25) window.setTimeout(() => renderMotions(attempt + 1), 200);
    return;
  }

  bar.innerHTML = '';
  groups.forEach((group) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = group;
    button.title = `播放 ${group}`;
    button.addEventListener('click', () => {
      model?.startRandomMotion(group, 3 /* PriorityForce */);
    });
    bar.appendChild(button);
  });
}

function selectSkin(index: number): void {"""

ok &= edit(skins, "\nfunction selectSkin(index: number): void {", motion_block, "skins.ts 动作按钮函数")

ok &= edit(
    skins,
    "  playVoice(entry.asset);\n}",
    "  playVoice(entry.asset);\n  renderMotions();\n}",
    "skins.ts 切换后刷新动作按钮",
)

ok &= edit(
    skins,
    "  const now = el('div');\n  now.id = 'skin-title';",
    "  const motions = el('div');\n  motions.id = 'motion-bar';\n\n  const now = el('div');\n  now.id = 'skin-title';",
    "skins.ts 动作栏容器",
)

ok &= edit(
    skins,
    "  panel.append(head, search, list, now);",
    "  panel.append(head, search, list, motions, now);",
    "skins.ts 挂载动作栏",
)

ok &= edit(
    html,
    "    #skin-title {",
    """    #motion-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      max-height: 120px;
      overflow-y: auto;
      padding: 2px 0;
    }
    #motion-bar button {
      font-size: 11px;
      padding: 2px 6px;
      border-radius: 6px;
      border: 1px solid rgba(255, 255, 255, 0.12);
      background: rgba(255, 255, 255, 0.06);
      color: inherit;
      cursor: pointer;
    }
    #motion-bar button:hover {
      background: rgba(94, 165, 255, 0.24);
    }
    #skin-panel.collapsed #motion-bar {
      display: none;
    }
    #skin-title {""",
    "index.html 动作栏样式",
)

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
