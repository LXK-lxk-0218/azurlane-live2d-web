"""用模型自带的 Touch* 位置作锚点来分区，修「只显示 body」的问题。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\lappmodel.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

if "partAnchorYs" in text:
    print("已存在")
    sys.exit(0)

# 1) 在 hitTestParts 之前插入锚点缓存方法
anchor_helper = """  /**
   * 三个标准热区的垂直中心（模型坐标系），用作分区的锚点。
   * 这样不依赖坐标轴方向，也不会被画布裁剪影响。
   */
  private partAnchorYs(): Map<string, number> {
    if (this._anchorY != null) {
      return this._anchorY;
    }
    const map = new Map<string, number>();
    const count: number = this._model.getDrawableCount();
    const wanted = ['TouchHead', 'TouchSpecial', 'TouchBody'];

    for (let i = 0; i < count; i++) {
      const name = this._model.getDrawableId(i).getString().s;
      if (wanted.indexOf(name) < 0) continue;
      const verts = this._model.getDrawableVertexPositions(i);
      let sum = 0;
      let n = 0;
      for (let v = 1; v < verts.length; v += 2) {
        sum += verts[v];
        n++;
      }
      if (n > 0) map.set(name, sum / n);
    }

    this._anchorY = map;
    return map;
  }

  /**
   * 任意部位的命中检测"""

text = text.replace("  /**\n   * 任意部位的命中检测", anchor_helper, 1)

# 2) 分区逻辑改用锚点
old_zone = """    let zone = '';
    if (bestName) {
      zone = bestY > 0.7 ? 'head' : bestY > 0.45 ? 'chest' : 'body';
    }
    return { name: bestName, zone };"""
new_zone = """    let zone = '';
    if (bestName) {
      const anchors = this.partAnchorYs();
      if (anchors.size >= 2) {
        // 找 y 最接近的锚点，方向无关
        let nearest = '';
        let nearestDist = Number.MAX_VALUE;
        anchors.forEach((anchorY: number, anchorName: string) => {
          const dist = Math.abs(anchorY - bestY);
          if (dist < nearestDist) {
            nearestDist = dist;
            nearest = anchorName;
          }
        });
        zone =
          nearest === 'TouchHead'
            ? 'head'
            : nearest === 'TouchSpecial'
              ? 'chest'
              : 'body';
      } else {
        zone = bestY > 0.7 ? 'head' : bestY > 0.45 ? 'chest' : 'body';
      }
    }
    return { name: bestName, zone };"""

if old_zone not in text:
    print("!! 分区逻辑锚点缺失")
    sys.exit(1)

text = text.replace(old_zone, new_zone, 1)

# 3) 字段
old_field = "  private _paramOverrides = new Map<string, number>();"
new_field = "  private _paramOverrides = new Map<string, number>();\n\n  private _anchorY: Map<string, number> | null = null;"
if old_field in text and "_anchorY:" not in text:
    text = text.replace(old_field, new_field, 1)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("锚点分区完成")
