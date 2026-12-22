"""启动回退逻辑（CRLF 安全版）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "resolveStartIndex" in text:
    print("已存在")
    sys.exit(0)

pattern = re.compile(
    r"  const url = new URL\(location\.href\);\r?\n"
    r"  const wanted = url\.searchParams\.get\('model'\);\r?\n"
    r"  const preferred = wanted \?\? 'bisimai_2';\r?\n"
    r"  const start = entries\.findIndex\(\(e\) => e\.asset === preferred\);\r?\n"
    r"  selectSkin\(start >= 0 \? start : 0\);"
)

if not pattern.search(text):
    print("!! 仍未匹配")
    sys.exit(1)

replacement = (
    "  const url = new URL(location.href);\r\n"
    "  const wanted = url.searchParams.get('model');\r\n"
    "  const preferred = wanted ?? 'bisimai_2';\r\n"
    "  const start = await resolveStartIndex(entries, preferred);\r\n"
    "  selectSkin(start);"
)
text = pattern.sub(lambda m: replacement, text, count=1)

helper = (
    "/**\r\n"
    " * 挑选启动要显示的皮肤：\r\n"
    " * 优先 ?model= 指定的或默认的 bisimai_2；若该资源文件不存在（用户只放了部分素材），\r\n"
    " * 依次往后试，最多 30 套，避免一进来就是黑屏。\r\n"
    " */\r\n"
    "async function resolveStartIndex(all: SkinEntry[], preferred: string): Promise<number> {\r\n"
    "  const first = all.findIndex((entry) => entry.asset === preferred);\r\n"
    "  if (first < 0) return 0;\r\n"
    "\r\n"
    "  const exists = async (entry: SkinEntry): Promise<boolean> => {\r\n"
    "    try {\r\n"
    "      const target = `${LAppDefine.ResourcesPath}${entry.asset}/${entry.asset}.model3.json`;\r\n"
    "      const response = await fetch(target, { method: 'HEAD', cache: 'no-store' });\r\n"
    "      return response.ok;\r\n"
    "    } catch {\r\n"
    "      return false;\r\n"
    "    }\r\n"
    "  };\r\n"
    "\r\n"
    "  if (await exists(all[first])) return first;\r\n"
    "\r\n"
    "  for (let i = 1; i < Math.min(all.length, 30); i++) {\r\n"
    "    const idx = (first + i) % all.length;\r\n"
    "    if (await exists(all[idx])) {\r\n"
    "      console.warn(`[skins] ${preferred} 不可用，回退到 ${all[idx].asset}`);\r\n"
    "      return idx;\r\n"
    "    }\r\n"
    "  }\r\n"
    "  return first;\r\n"
    "}\r\n"
    "\r\n"
)

anchor = "  LAppDefine.ModelDir.length = 0;"
if anchor not in text:
    print("!! 缺 ModelDir 锚点")
    sys.exit(1)
text = text.replace(anchor, helper + anchor, 1)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("已加入启动回退逻辑（CRLF 版）")
