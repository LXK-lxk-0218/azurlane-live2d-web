"""网页增加「中文名 / 原文名」切换。"""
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
    '      <label class="mini-toggle">文本\n',
    '      <label class="mini-toggle"><input id="zh-names" type="checkbox" checked>中文名</label>\n'
    '      <label class="mini-toggle">文本\n',
    "中文名开关",
)

sub(
    SKINS,
    "  ship: string;\n  skin: string;",
    "  ship: string;\n  skin: string;\n  shipZh?: string;\n  skinZh?: string;",
    "类型字段",
)

sub(
    SKINS,
    "let bindings: Bindings = loadBindings();",
    "let bindings: Bindings = loadBindings();\nlet zhNames = window.localStorage.getItem('azuregravure.zhNames') !== 'off';",
    "状态变量",
)

sub(
    SKINS,
    "function selectSkin(index: number): void {",
    """/** 显示用的名字：优先中文（若开关打开且有译文） */
function displayShip(entry: SkinEntry): string {
  return zhNames && entry.shipZh ? entry.shipZh : entry.ship || entry.asset;
}

function displaySkin(entry: SkinEntry): string {
  return zhNames ? entry.skinZh || entry.skin || '' : entry.skin || '';
}

function displayLabel(entry: SkinEntry): string {
  const skin = displaySkin(entry);
  return skin ? `${displayShip(entry)} · ${skin}` : displayShip(entry);
}

function selectSkin(index: number): void {""",
    "名字函数",
)

sub(
    SKINS,
    "  if (titleEl) titleEl.textContent = `${entry.ship || entry.asset} · ${entry.skin || ''}`;",
    "  if (titleEl) titleEl.textContent = displayLabel(entry);",
    "标题用中文",
)

sub(
    SKINS,
    "    li.textContent = entry.ship ? `${entry.ship} · ${entry.skin}` : entry.asset;",
    "    li.textContent = entry.ship ? displayLabel(entry) : entry.asset;",
    "列表用中文",
)

sub(
    SKINS,
    "  const textSelect = byId('text-lang') as HTMLSelectElement | null;",
    """  const zhToggle = byId('zh-names') as HTMLInputElement | null;
  if (zhToggle) {
    zhToggle.checked = zhNames;
    zhToggle.addEventListener('change', () => {
      zhNames = zhToggle.checked;
      window.localStorage.setItem('azuregravure.zhNames', zhNames ? 'on' : 'off');
      const searchValue = (byId('search') as HTMLInputElement | null)?.value ?? '';
      renderList(searchValue);
      if (currentEntry && titleEl) titleEl.textContent = displayLabel(currentEntry);
    });
  }

  const textSelect = byId('text-lang') as HTMLSelectElement | null;""",
    "开关接线",
)

sys.exit(0 if ok else 1)
