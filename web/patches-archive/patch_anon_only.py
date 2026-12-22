"""残影修复第六轮：复位范围收窄到「匿名参数 ParamNNN」。

碧蓝航线用匿名参数（Param23 / Param158 …）切换服饰/差分部件；
而 ParamArmUpperLMoveAngel、ParamBodyUpperZ 这类具名参数是**骨架姿态**，
复位它们就会造成手臂错位、两个手臂图层同时可见。
"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

MODEL = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\lappmodel.ts"

with io.open(MODEL, encoding="utf-8", newline="") as f:
    text = f.read()

old = re.compile(r"  public resetVariantParameters\(\): void \{.*?\n  \}\n", re.S)
new = """  public resetVariantParameters(): void {
    if (this._model == null) {
      return;
    }
    // 只碰匿名参数（ParamNNN）——它们才是服饰/差分开关；
    // 具名参数（ParamArm*、ParamBody*、ParamBrow* 等）是骨架姿态，复位会导致手臂错位/重复
    const anonymous = /^Param\\d+$/;
    const driven = this._motionParamIds;

    if (this._baselineParams != null) {
      for (const p of this._baselineParams) {
        if (!anonymous.test(p.name)) continue;
        if (driven != null && driven.has(p.name)) continue;
        this._model.setParameterValueByIndex(p.i, p.v);
      }
      return;
    }

    const count: number = this._model.getParameterCount();
    for (let i = 0; i < count; i++) {
      const name: string = this._model.getParameterId(i).getString().s;
      if (!anonymous.test(name)) continue;
      if (driven != null && driven.has(name)) continue;
      this._model.setParameterValueByIndex(i, this._model.getParameterDefaultValue(i));
    }
  }
"""

if "anonymous.test" in text:
    print("已存在")
    sys.exit(0)

if not old.search(text):
    print("!! 未找到 resetVariantParameters")
    sys.exit(1)

text = old.sub(new, text, count=1)

with io.open(MODEL, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("复位范围已收窄为匿名参数")
