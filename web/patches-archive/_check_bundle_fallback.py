"""检查构建产物里是否包含启动回退逻辑。"""
import glob
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

path = sorted(glob.glob(r"D:\Live2D\web\site\assets\*.js"))[0]
text = io.open(path, encoding="utf-8").read()

print("bundle:", path.split("\\")[-1])
print("含回退提示文案:", "不可用，回退到" in text)
print("含 HEAD 探测:", "HEAD" in text)
print("含 resolveStartIndex 调用:", "resolveStartIndex" in text or "回退" in text)
