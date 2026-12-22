"""动作按钮按固定优先级排序（登录 → 待机 → 主界面 → 点击 → 触摸 → 其他）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "MOTION_GROUP_ORDER" in text:
    print("已存在")
    sys.exit(0)

helper = """/**
 * 动作按钮的展示顺序：越靠前越常用。
 * 同一基础名带数字后缀的（idle / idle2 / idle10）按数字升序排。
 */
const MOTION_GROUP_ORDER = [
  'login',
  'idle',
  'home',
  'main',
  'touch_head',
  'touch_body',
  'touch_special',
  'touch_idle',
  'touch_drag',
  'mission',
  'mission_complete',
  'mail',
  'complete',
  'wedding',
  'effect',
];

function motionGroupRank(group: string): [number, number] {
  const match = /^(.*?)(\\d+)$/.exec(group);
  const base = match ? match[1] : group;
  const suffix = match ? Number(match[2]) : 0;

  let rank = MOTION_GROUP_ORDER.indexOf(base);
  if (rank < 0) {
    rank = MOTION_GROUP_ORDER.findIndex((item) => base.startsWith(item));
  }
  if (rank < 0) rank = MOTION_GROUP_ORDER.length;
  return [rank, suffix];
}

function compareMotionGroups(a: string, b: string): number {
  const [rankA, suffixA] = motionGroupRank(a);
  const [rankB, suffixB] = motionGroupRank(b);
  if (rankA !== rankB) return rankA - rankB;
  if (suffixA !== suffixB) return suffixA - suffixB;
  return a.localeCompare(b);
}

function renderMotions(attempt = 0): void {"""

text = text.replace("function renderMotions(attempt = 0): void {", helper, 1)

old = "  const groups = model?.getMotionGroups?.() ?? [];"
new = "  const groups = (model?.getMotionGroups?.() ?? []).slice().sort(compareMotionGroups);"

if old not in text:
    print("!! groups 锚点缺失")
    sys.exit(1)

text = text.replace(old, new, 1)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("动作排序已加入")
