"""Add hit areas + motion API to the Azure Gravure web viewer.

1. lappdefine.ts        add HitAreaNameSpecial
2. lappmodel.ts         add getMotionGroups() and loadAssetsFromJson()
3. lapplive2dmanager.ts inject HitAreas into model3.json, expose getCurrentModel(),
                        route taps to touch_head / touch_body / touch_special and play the matching voice
"""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src"


def edit(name, old, new, label):
    path = os.path.join(DEMO, name)
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if new in text:
        print(f"  {name}: {label} 已存在")
        return True
    if old not in text:
        print(f"  {name}: !! 找不到 {label}")
        return False
    text = text.replace(old, new, 1)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"  {name}: {label} 完成")
    return True


ok = True

ok &= edit(
    "lappdefine.ts",
    "export const HitAreaNameBody = 'TouchBody';",
    "export const HitAreaNameBody = 'TouchBody';\nexport const HitAreaNameSpecial = 'TouchSpecial';",
    "HitAreaNameSpecial",
)

model_methods = """  /**
   * モデルが持つモーショングループ名の一覧（UI のボタン生成に使う）
   */
  public getMotionGroups(): string[] {
    const groups: string[] = [];
    if (this._modelSetting == null) {
      return groups;
    }
    const count: number = this._modelSetting.getMotionGroupCount();
    for (let i = 0; i < count; i++) {
      groups.push(this._modelSetting.getMotionGroupName(i));
    }
    return groups;
  }

  /**
   * model3.json を文字列から読み込む。
   * 素材には HitAreas が無いので、呼び出し側で注入してから渡す。
   */
  public loadAssetsFromJson(dir: string, fileName: string, json: string): void {
    this._modelHomeDir = dir;
    const bytes: Uint8Array = new TextEncoder().encode(json);
    const setting: ICubismModelSetting = new CubismModelSettingJson(
      bytes.buffer as ArrayBuffer,
      bytes.byteLength
    );
    this._state = LoadStep.LoadModel;
    this.setupModel(setting);
  }

  /**
   * モーションデータをグループ名から一括でロードする。"""
ok &= edit(
    "lappmodel.ts",
    "  /**\n   * モーションデータをグループ名から一括でロードする。",
    model_methods,
    "getMotionGroups/loadAssetsFromJson",
)

old_change = """    const model: string = LAppDefine.ModelDir[index];
    const modelPath: string = LAppDefine.ResourcesPath + model + '/';
    let modelJsonName: string = LAppDefine.ModelDir[index];
    modelJsonName += '.model3.json';

    this.releaseAllModel();
    const instance = new LAppModel();
    instance.setSubdelegate(this._subdelegate);
    instance.loadAssets(modelPath, modelJsonName);
    this._models.pushBack(instance);
  }"""
new_change = """    const model: string = LAppDefine.ModelDir[index];
    const modelPath: string = LAppDefine.ResourcesPath + model + '/';
    const modelJsonName: string = `${model}.model3.json`;

    this.releaseAllModel();
    const instance = new LAppModel();
    instance.setSubdelegate(this._subdelegate);

    // 碧蓝航线的 model3.json 没有 HitAreas，这里补上 Unity 版用的三个命中区
    const hitAreas = [
      { Name: LAppDefine.HitAreaNameHead, Id: LAppDefine.HitAreaNameHead },
      { Name: LAppDefine.HitAreaNameBody, Id: LAppDefine.HitAreaNameBody },
      { Name: LAppDefine.HitAreaNameSpecial, Id: LAppDefine.HitAreaNameSpecial },
    ];
    fetch(`${modelPath}${modelJsonName}`)
      .then((response) => response.json())
      .then((json: { HitAreas?: unknown[] }) => {
        if (!json.HitAreas || json.HitAreas.length === 0) {
          json.HitAreas = hitAreas;
        }
        instance.loadAssetsFromJson(modelPath, modelJsonName, JSON.stringify(json));
      })
      .catch(() => instance.loadAssets(modelPath, modelJsonName));

    this._models.pushBack(instance);
  }

  /**
   * 現在表示中のモデル
   */
  public getCurrentModel(): LAppModel {
    return this._models.at(0);
  }"""
ok &= edit("lapplive2dmanager.ts", old_change, new_change, "changeScene 注入 HitAreas")

old_tap = """    if (model.hitTest(LAppDefine.HitAreaNameHead, x, y)) {
      if (LAppDefine.DebugLogEnable) {
        LAppPal.printMessage(`[APP]hit area: [${LAppDefine.HitAreaNameHead}]`);
      }
      model.setRandomExpression();
    } else if (model.hitTest(LAppDefine.HitAreaNameBody, x, y)) {
      if (LAppDefine.DebugLogEnable) {
        LAppPal.printMessage(`[APP]hit area: [${LAppDefine.HitAreaNameBody}]`);
      }
      model.startRandomMotion(
        LAppDefine.MotionGroupTapBody,
        LAppDefine.PriorityNormal,
        this.finishedMotion,
        this.beganMotion
      );
    }"""
new_tap = """    const play = (hitArea: string, group: string): boolean => {
      if (!model.hitTest(hitArea, x, y)) {
        return false;
      }
      if (LAppDefine.DebugLogEnable) {
        LAppPal.printMessage(`[APP]hit area: [${hitArea}] -> ${group}`);
      }
      model.startRandomMotion(
        group,
        LAppDefine.PriorityForce,
        this.finishedMotion,
        this.beganMotion
      );
      const asset = LAppDefine.ModelDir[this._sceneIndex];
      if (asset) {
        const audio = new Audio(`/VoicesByAction/${asset}/${group}.ogg`);
        audio.volume = 0.9;
        audio.play().catch(() => {
          /* 自动播放策略 / 没有该语音时静默 */
        });
      }
      return true;
    };

    // 特写 → 头 → 身体，命中一个就停
    if (
      play(LAppDefine.HitAreaNameSpecial, 'touch_special') ||
      play(LAppDefine.HitAreaNameHead, 'touch_head') ||
      play(LAppDefine.HitAreaNameBody, LAppDefine.MotionGroupTapBody)
    ) {
      return;
    }

    // 没命中任何热区时，退化为随机表情（只有带表情的模型才有效果）
    model.setRandomExpression();"""
ok &= edit("lapplive2dmanager.ts", old_tap, new_tap, "onTap 命中区路由")

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
