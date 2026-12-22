"""把「拖动形变」开关接到实际状态上。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

old = "  const gyroBtn = byId('gyro-btn');"
new = """  const partToggle = byId('part-feedback') as HTMLInputElement | null;
  partToggle?.addEventListener('change', () => {
    partFeedbackEnabled = !!partToggle.checked;
    if (!partFeedbackEnabled) {
      currentModel()?.clearParameterOverrides();
      dragParams.forEach((item) => dragCurrent.set(item.id, dragRest.get(item.id) ?? 0));
    }
  });

  const gyroBtn = byId('gyro-btn');"""

if "partToggle" in text:
    print("已存在")
elif old in text:
    text = text.replace(old, new, 1)
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("接线完成")
else:
    print("!! 锚点缺失")
    sys.exit(1)
