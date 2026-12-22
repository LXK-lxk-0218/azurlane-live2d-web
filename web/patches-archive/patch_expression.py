"""合成表情：没有 exp3 素材时用参数覆盖，提供 默认/笑颜/惊讶/害羞。"""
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


# 1) LAppModel 增加运行时表情注册
sub(
    MODEL,
    "import { ACubismMotion } from '@framework/motion/acubismmotion';",
    "import { ACubismMotion } from '@framework/motion/acubismmotion';\nimport { CubismExpressionMotion } from '@framework/motion/cubismexpressionmotion';",
    "导入 CubismExpressionMotion",
)

sub(
    MODEL,
    "  public setExpression(expressionId: string): void {",
    """  /**
   * 运行时注册一个表情（素材没有 exp3 时用合成表情）
   */
  public registerExpression(name: string, json: string): boolean {
    const bytes: Uint8Array = new TextEncoder().encode(json);
    const motion = CubismExpressionMotion.create(
      bytes.buffer as ArrayBuffer,
      bytes.byteLength
    );
    if (motion == null) {
      return false;
    }
    this._expressions.setValue(name, motion);
    return true;
  }

  public setExpression(expressionId: string): void {""",
    "registerExpression",
)

# 2) 抽屉里加表情下拉
sub(
    HTML,
    '      <div id="motion-bar"></div>\n    </div>',
    '      <div id="motion-bar"></div>\n      <div class="section-label" style="margin-top:8px"><span>表情</span></div>\n      '
    '<select id="expr-select">\n        <option value="">默认</option>\n        <option value="笑颜">笑颜</option>\n        '
    '<option value="惊讶">惊讶</option>\n        <option value="害羞">害羞</option>\n      </select>\n    </div>',
    "表情下拉框",
)

sub(
    HTML,
    "    #text-lang {",
    """    #expr-select {
      width: 100%;
      padding: 5px 8px;
      border-radius: 8px;
      border: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.05);
      color: var(--text);
      font-size: 11px;
      outline: none;
    }
    #text-lang {""",
    "表情下拉样式",
)

# 3) skins.ts：注册 + 应用
sub(
    SKINS,
    "function renderMotions(attempt = 0): void {",
    """const SYNTH_EXPRESSIONS: Record<string, Array<{ Id: string; Value: number; Blend: string }>> = {
  默认: [
    { Id: 'ParamMouthForm', Value: 0, Blend: 'Overwrite' },
    { Id: 'ParamCheek', Value: 0, Blend: 'Overwrite' },
    { Id: 'ParamBrowLY', Value: 0, Blend: 'Overwrite' },
    { Id: 'ParamMouthOpenY', Value: 0, Blend: 'Overwrite' },
  ],
  笑颜: [
    { Id: 'ParamMouthForm', Value: 1, Blend: 'Add' },
    { Id: 'ParamCheek', Value: 0.8, Blend: 'Add' },
    { Id: 'ParamBrowLY', Value: 0.4, Blend: 'Add' },
  ],
  惊讶: [
    { Id: 'ParamMouthOpenY', Value: 1, Blend: 'Add' },
    { Id: 'ParamBrowLY', Value: 0.9, Blend: 'Add' },
    { Id: 'ParamEyeLOpen', Value: 1, Blend: 'Add' },
    { Id: 'ParamEyeROpen', Value: 1, Blend: 'Add' },
  ],
  害羞: [
    { Id: 'ParamCheek', Value: 1, Blend: 'Add' },
    { Id: 'ParamMouthForm', Value: 0.5, Blend: 'Add' },
    { Id: 'ParamBrowLY', Value: 0.3, Blend: 'Add' },
  ],
};

let expressionsReadyFor = '';

function ensureExpressions(model: LAppModel | undefined): void {
  if (!model || expressionsReadyFor === currentAsset) return;
  expressionsReadyFor = currentAsset;
  Object.keys(SYNTH_EXPRESSIONS).forEach((name) => {
    model.registerExpression(
      name,
      JSON.stringify({ FadeInTime: 0.4, FadeOutTime: 0.4, Parameters: SYNTH_EXPRESSIONS[name] })
    );
  });
}

function renderMotions(attempt = 0): void {""",
    "合成表情数据与注册",
)

sub(
    SKINS,
    "  if (motionCountEl) motionCountEl.textContent = String(groups.length);",
    "  if (motionCountEl) motionCountEl.textContent = String(groups.length);\n  ensureExpressions(model);",
    "渲染时注册表情",
)

sub(
    SKINS,
    "  const randomBtn = byId('random-btn');",
    """  const randomBtn = byId('random-btn');
  const exprSelect = byId('expr-select') as HTMLSelectElement | null;
  exprSelect?.addEventListener('change', () => {
    const model = currentModel();
    const name = exprSelect.value || '默认';
    model?.setExpression(name);
  });""",
    "表情切换事件",
)

sys.exit(0 if ok else 1)
