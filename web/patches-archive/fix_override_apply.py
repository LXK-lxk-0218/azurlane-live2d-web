"""把参数覆盖真正插入到 _model.update() 之前。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\lappmodel.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

anchor = """    // ポーズの設定
    if (this._pose != null) {
      this._pose.updateParameters(this._model, deltaTimeSeconds);
    }

    this._model.update();"""

new = """    // ポーズの設定
    if (this._pose != null) {
      this._pose.updateParameters(this._model, deltaTimeSeconds);
    }

    // 部位参数覆盖（拖动形变），必须在 _model.update() 之前写入
    if (this._paramOverrides.size > 0) {
      this._paramOverrides.forEach((value: number, name: string) => {
        this._model.setParameterValueById(
          CubismFramework.getIdManager().getId(name),
          value
        );
      });
    }

    this._model.update();"""

if "部位参数覆盖" in text:
    print("已存在")
elif anchor in text:
    text = text.replace(anchor, new, 1)
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("插入完成")
else:
    print("!! 锚点缺失")
    sys.exit(1)
