/**
 * Copyright(c) Live2D Inc. All rights reserved.
 *
 * Use of this source code is governed by the Live2D Open Software license
 * that can be found at https://www.live2d.com/eula/live2d-open-software-license-agreement_en.html.
 */

import { CubismMatrix44 } from '@framework/math/cubismmatrix44';
import { ACubismMotion } from '@framework/motion/acubismmotion';
import { csmVector } from '@framework/type/csmvector';

import * as LAppDefine from './lappdefine';
import { LAppModel } from './lappmodel';
import { LAppPal } from './lapppal';
import { LAppSubdelegate } from './lappsubdelegate';
import * as shipL2D from './ship_l2d';

/**
 * サンプルアプリケーションにおいてCubismModelを管理するクラス
 * モデル生成と破棄、タップイベントの処理、モデル切り替えを行う。
 */
export class LAppLive2DManager {
  /**
   * 現在のシーンで保持しているすべてのモデルを解放する
   */
  private releaseAllModel(): void {
    for (let i = 0; i < this._models.getSize(); i++) {
      this._models.at(i).cancelPendingLoads();
    }
    this._models.clear();
  }

  /**
   * 画面をドラッグした時の処理
   *
   * @param x 画面のX座標
   * @param y 画面のY座標
   */
  public onDrag(x: number, y: number): void {
    const model: LAppModel = this._models.at(0);
    if (model) {
      model.setDragging(x, y);
    }
  }

  /**
   * 画面をタップした時の処理
   *
   * @param x 画面のX座標
   * @param y 画面のY座標
   */
  public onTap(x: number, y: number): void {
    const current: LAppModel = this._models.at(0);
    if (!current) {
      return;
    }

    // 官方 ship_l2d 命中区优先：命中后不再走三热区兜底
    if (shipL2D.handleTap(current, x, y)) {
      return;
    }

    // 连点保护：500ms 内只认一次，避免动作被反复打断
    const now = performance.now();
    if (now - this._lastTapTime < 500) {
      return;
    }
    this._lastTapTime = now;

    if (LAppDefine.DebugLogEnable) {
      LAppPal.printMessage(
        `[APP]tap point: {x: ${x.toFixed(2)} y: ${y.toFixed(2)}}`
      );
    }

    const model: LAppModel = current;

    // ougen_8 的 ship_l2d 激活时，通用热区/兜底动作也走主行为完成后再执行的队列；
    // 其它皮肤保持原逻辑（requestAction 返回 false）
    const trigger = (group: string): void => {
      if (shipL2D.requestAction(model, group)) {
        return;
      }
      model.startRandomMotion(
        group,
        LAppDefine.PriorityForce,
        this.finishedMotion,
        this.beganMotion
      );
      // 语音交给 skins.ts 处理（那边有「动作 → 语音」绑定表）
      window.dispatchEvent(
        new CustomEvent('azuregravure:voice', { detail: { group } })
      );
    };

    const play = (hitArea: string, group: string): boolean => {
      if (!model.hitTest(hitArea, x, y)) {
        return false;
      }
      if (LAppDefine.DebugLogEnable) {
        LAppPal.printMessage(`[APP]hit area: [${hitArea}] -> ${group}`);
      }
      trigger(group);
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

    // 没有命中三个标准热区时，退化为「任意部位」判定：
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

    trigger(group);
  }

  /**
   * 画面を更新するときの処理
   * モデルの更新処理及び描画処理を行う
   */
  public onUpdate(): void {
    const { width, height } = this._subdelegate.getCanvas();

    const projection: CubismMatrix44 = new CubismMatrix44();
    const model: LAppModel = this._models.at(0);

    if (model.getModel()) {
      if (model.getModel().getCanvasWidth() > 1.0 && width < height) {
        // 横に長いモデルを縦長ウィンドウに表示する際モデルの横サイズでscaleを算出する
        model.getModelMatrix().setWidth(2.0);
        projection.scale(1.0, width / height);
      } else {
        projection.scale(height / width, 1.0);
      }

      // 必要があればここで乗算
      if (this._viewMatrix != null) {
        projection.multiplyByMatrix(this._viewMatrix);
      }
    }

    model.update();
    model.draw(projection); // 参照渡しなのでprojectionは変質する。
  }

  /**
   * 次のシーンに切りかえる
   * サンプルアプリケーションではモデルセットの切り替えを行う。
   */
  public nextScene(): void {
    const no: number =
      (this._sceneIndex + 1) % Math.max(LAppDefine.ModelDir.length, 1);
    this.changeScene(no);
  }

  /**
   * シーンを切り替える
   * サンプルアプリケーションではモデルセットの切り替えを行う。
   * @param index
   */
  public changeScene(index: number): void {
    this._sceneIndex = index;

    if (LAppDefine.DebugLogEnable) {
      LAppPal.printMessage(`[APP]model index: ${this._sceneIndex}`);
    }

    // ModelDir[]に保持したディレクトリ名から
    // model3.jsonのパスを決定する。
    // ディレクトリ名とmodel3.jsonの名前を一致させておくこと。
    const model: string = LAppDefine.ModelDir[index];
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
  public getModelCount(): number {
    return this._models.getSize();
  }

  public getCurrentModel(): LAppModel {
    return this._models.at(0);
  }

  public setViewMatrix(m: CubismMatrix44) {
    for (let i = 0; i < 16; i++) {
      this._viewMatrix.getArray()[i] = m.getArray()[i];
    }
  }

  /**
   * モデルの追加
   */
  public addModel(sceneIndex: number = 0): void {
    this._sceneIndex = sceneIndex;
    this.changeScene(this._sceneIndex);
  }

  /**
   * コンストラクタ
   */
  public constructor() {
    this._subdelegate = null;
    this._viewMatrix = new CubismMatrix44();
    this._models = new csmVector<LAppModel>();
    this._sceneIndex = 0;
  }

  /**
   * 解放する。
   */
  public release(): void {}

  /**
   * 初期化する。
   * @param subdelegate
   */
  public initialize(subdelegate: LAppSubdelegate): void {
    this._subdelegate = subdelegate;
    this.changeScene(this._sceneIndex);
  }

  /**
   * 自身が所属するSubdelegate
   */
  private _subdelegate: LAppSubdelegate;

  _viewMatrix: CubismMatrix44; // モデル描画に用いるview行列
  _models: csmVector<LAppModel>; // モデルインスタンスのコンテナ
  private _sceneIndex: number;
  private _lastTapTime = 0; // 表示するシーンのインデックス値

  // モーション再生開始のコールバック関数
  beganMotion = (self: ACubismMotion): void => {
    LAppPal.printMessage('Motion Began:');
    console.log(self);
  };
  // モーション再生終了のコールバック関数
  finishedMotion = (self: ACubismMotion): void => {
    LAppPal.printMessage('Motion Finished:');
    console.log(self);
  };
}
