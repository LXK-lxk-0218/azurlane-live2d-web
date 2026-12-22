"""去掉动作按钮的右键解绑，改成「再点一次同一语音即解绑」。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

# 1) 移除右键解绑
pattern = re.compile(
    r"\n    button\.addEventListener\('contextmenu', \(event\) => \{\n      event\.preventDefault\(\);\n      setBinding\(asset, group, ''\);\n      renderMotions\(\);\n    \}\);\n",
)
if pattern.search(text):
    text = pattern.sub("\n", text, count=1)
    print("已移除右键解绑")
else:
    print("右键解绑不存在")

# 2) 同一条语音再点一次即解绑
old = """    button.addEventListener('click', () => {
      model?.startRandomMotion(group, 3 /* PriorityForce */);
      const fallback = `${group}.ogg`;"""
new = """    button.addEventListener('click', () => {
      model?.startRandomMotion(group, 3 /* PriorityForce */);

      // 选中的语音和当前绑定相同 → 视为解绑
      if (selectedVoice && selectedVoice === bound) {
        setBinding(asset, group, '');
        selectedVoice = '';
        renderMotions();
        renderVoices();
        return;
      }

      const fallback = `${group}.ogg`;"""

if "视为解绑" in text:
    print("解绑逻辑已存在")
elif old in text:
    text = text.replace(old, new, 1)
    print("已加入再次点击解绑")
else:
    print("!! 锚点缺失")

# 3) 提示文案
text = text.replace(
    "      ? `播放 ${group}，同时播放 ${bound}（右键解绑）`",
    "      ? `播放 ${group}，同时播放 ${bound}（选中同一条语音再点一次可解绑）`",
)
text = text.replace(
    "chip.title = `播放 ${file}；选中后再点动作按钮可绑定`;",
    "chip.title = `播放 ${file}；选中后再点动作按钮可绑定`;",
)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

left = [l.strip() for l in text.splitlines() if "contextmenu" in l]
print("残留 contextmenu 行:", left)
