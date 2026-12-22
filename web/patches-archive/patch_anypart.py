"""任意部位点击：遍历所有 drawable 命中，按高度分三区触发不同动作。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
MODEL = rf"{DEMO}\src\lappmodel.ts"
MANAGER = rf"{DEMO}\src\lapplive2dmanager.ts"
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
    MODEL,
    "  /**\n   * 找出模型自带的部位参数",
    """  /**
   * 任意部位的命中检测：返回被点中的 drawable 名，以及它属于哪个高度段
   */
  public hitTestParts(
    x: number,
    y: number
  ): { name: string; zone: string } {
    if (this._model == null) {
      return { name: '', zone: '' };
    }

    const count: number = this._model.getDrawableCount();
    const orders: Int32Array = this._model.getDrawableRenderOrders();
    const height: number = this._model.getCanvasHeight() || 1;

    let bestName = '';
    let bestOrder = -1;
    let bestY = 0;

    for (let i = 0; i < count; i++) {
      if (!this._model.getDrawableDynamicFlagIsVisible(i)) continue;
      if (this._model.getDrawableOpacity(i) < 0.4) continue;

      const id = this._model.getDrawableId(i);
      if (!this.isHit(id, x, y)) continue;

      const order = orders[i];
      if (order < bestOrder) continue;

      const verts = this._model.getDrawableVertexPositions(i);
      let sum = 0;
      let n = 0;
      for (let v = 1; v < verts.length; v += 2) {
        sum += verts[v];
        n++;
      }
      const avgY = n > 0 ? sum / n : 0;

      bestOrder = order;
      bestName = id.getString().s;
      bestY = avgY / height;
    }

    let zone = '';
    if (bestName) {
      zone = bestY > 0.7 ? 'head' : bestY > 0.45 ? 'chest' : 'body';
    }
    return { name: bestName, zone };
  }

  /**
   * 找出模型自带的部位参数""",
    "hitTestParts",
)

sub(
    MANAGER,
    "    // 没命中任何热区时，退化为随机表情（只有带表情的模型才有效果）\n    model.setRandomExpression();",
    """    // 没有命中三个标准热区时，退化为「任意部位」判定：
    // 按被点中 drawable 的高度分头/胸/身三段，触发对应的动作与语音
    const parts = model.hitTestParts(x, y);
    if (!parts.name) {
      return;
    }

    const group =
      parts.zone === 'head'
        ? 'touch_head'
        : parts.zone === 'chest'
          ? 'touch_special'
          : LAppDefine.MotionGroupTapBody;

    if (LAppDefine.DebugLogEnable) {
      LAppPal.printMessage(`[APP]part: ${parts.name} (${parts.zone}) -> ${group}`);
    }

    model.startRandomMotion(
      group,
      LAppDefine.PriorityForce,
      this.finishedMotion,
      this.beganMotion
    );
    window.dispatchEvent(
      new CustomEvent('azuregravure:voice', { detail: { group } })
    );""",
    "部位兜底",
)

sys.exit(0 if ok else 1)
