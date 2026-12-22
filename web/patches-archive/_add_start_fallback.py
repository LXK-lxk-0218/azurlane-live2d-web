"""启动时若默认模型文件不存在，自动往后找第一套可用资源（部分素材也能开箱即用）。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\skins.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "resolveStartIndex" in text:
    print("已存在")
    sys.exit(0)

old = """  const url = new URL(location.href);
  const wanted = url.searchParams.get('model');
  const preferred = wanted ?? 'bisimai_2';
  const start = entries.findIndex((e) => e.asset === preferred);
  selectSkin(start >= 0 ? start : 0);"""

new = """  const url = new URL(location.href);
  const wanted = url.searchParams.get('model');
  const preferred = wanted ?? 'bisimai_2';
  const start = await resolveStartIndex(entries, preferred);
  selectSkin(start);"""

if old not in text:
    print("!! 锚点缺失")
    sys.exit(1)

helper = """/**
 * 挑选启动要显示的皮肤：
 * 优先 ?model= 指定的或默认的 bisimai_2；若该资源文件不存在（用户只放了部分素材），
 * 依次往后试，最多 30 套，避免一进来就是黑屏。
 */
async function resolveStartIndex(all: SkinEntry[], preferred: string): Promise<number> {
  const first = all.findIndex((entry) => entry.asset === preferred);
  if (first < 0) return 0;

  const exists = async (entry: SkinEntry): Promise<boolean> => {
    try {
      const url = `${LAppDefine.ResourcesPath}${entry.asset}/${entry.asset}.model3.json`;
      const response = await fetch(url, { method: 'HEAD', cache: 'no-store' });
      return response.ok;
    } catch {
      return false;
    }
  };

  if (await exists(all[first])) return first;

  for (let i = 1; i < Math.min(all.length, 30); i++) {
    const idx = (first + i) % all.length;
    if (await exists(all[idx])) {
      console.warn(`[skins] ${preferred} 不可用，回退到 ${all[idx].asset}`);
      return idx;
    }
  }
  return first;
}

"""

text = text.replace(old, new, 1)
text = text.replace("  LAppDefine.ModelDir.length = 0;", helper + "  LAppDefine.ModelDir.length = 0;", 1)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("已加入启动回退逻辑")
