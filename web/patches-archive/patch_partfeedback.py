"""逐部位参数反馈：拖动时驱动模型自带的 touch_dragN / Paramtouch* 参数。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo"
HTML = rf"{DEMO}\index.html"
MODEL = rf"{DEMO}\src\lappmodel.ts"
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


# 1) 模型层：参数覆盖 + 发现部位参数
sub(
    MODEL,
    "  public registerExpression(name: string, json: string): boolean {",
    """  /**
   * 找出模型自带的部位参数（碧蓝航线用 touch_dragN / Paramtouch* 表示被拖动的形变）
   */
  public discoverPartParameters(): Array<{ id: string; min: number; max: number }> {
    const out: Array<{ id: string; min: number; max: number }> = [];
    if (this._model == null) {
      return out;
    }
    const count: number = this._model.getParameterCount();
    for (let i = 0; i < count; i++) {
      const name: string = this._model.getParameterId(i).getString().s;
      if (name.indexOf('touch_drag') !== 0 && name.indexOf('Paramtouch') !== 0) {
        continue;
      }
      out.push({
        id: name,
        min: this._model.getParameterMinimumValue(i),
        max: this._model.getParameterMaximumValue(i),
      });
    }
    return out;
  }

  /** 覆盖某个参数；传 null 取消覆盖 */
  public setParameterOverride(id: string, value: number | null): void {
    if (value == null) {
      this._paramOverrides.delete(id);
    } else {
      this._paramOverrides.set(id, value);
    }
  }

  public clearParameterOverrides(): void {
    this._paramOverrides.clear();
  }

  public registerExpression(name: string, json: string): boolean {""",
    "部位参数 API",
)

# 覆盖值必须写在 _model.update() 之前
sub(
    MODEL,
    "    //--------------------------------------------------------------------------\n    // モデルの更新\n",
    """    // 部位参数覆盖（拖动形变），必须在 _model.update() 之前写入
    if (this._paramOverrides.size > 0) {
      this._paramOverrides.forEach((value: number, name: string) => {
        this._model.setParameterValueById(
          CubismFramework.getIdManager().getId(name),
          value
        );
      });
    }

    //--------------------------------------------------------------------------
    // モデルの更新
""",
    "覆盖应用点",
)

sub(
    MODEL,
    "  private _subdelegate: LAppSubdelegate;",
    "  private _paramOverrides = new Map<string, number>();\n\n  private _subdelegate: LAppSubdelegate;",
    "覆盖表字段",
)

# 2) 抽屉里加开关
sub(
    HTML,
    '<label class="mini-toggle"><input id="idle-voice" type="checkbox" checked>待机台词</label>',
    '<label class="mini-toggle"><input id="idle-voice" type="checkbox" checked>待机台词</label>\n'
    '        <label class="mini-toggle"><input id="part-feedback" type="checkbox" checked>拖动形变</label>',
    "拖动形变开关",
)

# 3) 前端：拖动逻辑
sub(
    SKINS,
    "function bindGestures(): void {",
    """let partFeedbackEnabled = true;
let dragParams: Array<{ id: string; min: number; max: number }> = [];
let dragRest = new Map<string, number>();
let dragCurrent = new Map<string, number>();

function preparePartParameters(model: LAppModel | undefined): void {
  dragParams = [];
  dragRest.clear();
  dragCurrent.clear();
  if (!model) return;
  const found = model.discoverPartParameters();
  dragParams = found;
  found.forEach((p) => {
    const rest = Math.min(p.max, Math.max(p.min, 0));
    dragRest.set(p.id, rest);
    dragCurrent.set(p.id, rest);
  });
}

function applyPartFeedback(dx: number, dy: number): void {
  if (!partFeedbackEnabled || dragParams.length === 0) return;
  const model = currentModel();
  if (!model) return;

  const nx = Math.max(-1, Math.min(1, dx / (window.innerWidth * 0.3)));
  const ny = Math.max(-1, Math.min(1, dy / (window.innerHeight * 0.3)));

  dragParams.forEach((p, i) => {
    const rest = dragRest.get(p.id) ?? 0;
    const span = p.max - p.min || 1;
    const drive = i % 2 === 0 ? nx : ny;
    const value = rest + span * 0.4 * drive;
    const clamped = Math.max(p.min, Math.min(p.max, value));
    dragCurrent.set(p.id, clamped);
    model.setParameterOverride(p.id, clamped);
  });
}

function releasePartFeedback(): void {
  const model = currentModel();
  if (!model || dragParams.length === 0) return;

  const start = performance.now();
  const from = new Map(dragCurrent);
  const settle = (): void => {
    const t = Math.min(1, (performance.now() - start) / 260);
    dragParams.forEach((p) => {
      const rest = dragRest.get(p.id) ?? 0;
      const begin = from.get(p.id) ?? rest;
      const value = begin + (rest - begin) * t;
      model.setParameterOverride(p.id, t >= 1 ? null : value);
    });
    if (t < 1) requestAnimationFrame(settle);
    else model.clearParameterOverrides();
  };
  requestAnimationFrame(settle);
}

function bindGestures(): void {""",
    "拖动形变逻辑",
)

# 拖动时调用：在 pointermove 里加
sub(
    SKINS,
    "  window.addEventListener('pointerdown', (event) => {\n    if (!(event.target instanceof HTMLCanvasElement)) return;\n    downX = event.clientX;\n    downY = event.clientY;\n    downAt = performance.now();\n  });",
    """  let dragging = false;

  window.addEventListener('pointerdown', (event) => {
    if (!(event.target instanceof HTMLCanvasElement)) return;
    downX = event.clientX;
    downY = event.clientY;
    downAt = performance.now();
    dragging = true;
  });

  window.addEventListener('pointermove', (event) => {
    if (!dragging) return;
    applyPartFeedback(event.clientX - downX, event.clientY - downY);
  });""",
    "拖动事件",
)

# 松开时回弹
sub(
    SKINS,
    "    const dt = performance.now() - downAt;",
    "    dragging = false;\n    releasePartFeedback();\n\n    const dt = performance.now() - downAt;",
    "松开回弹",
)

# 切模型时重建参数表
sub(
    SKINS,
    "  ensureExpressions(model);",
    "  ensureExpressions(model);\n  preparePartParameters(model);",
    "切模型重建",
)

sys.exit(0 if ok else 1)
