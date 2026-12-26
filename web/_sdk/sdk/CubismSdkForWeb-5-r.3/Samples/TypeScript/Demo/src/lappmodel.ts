/**
 * Copyright(c) Live2D Inc. All rights reserved.
 *
 * Use of this source code is governed by the Live2D Open Software license
 * that can be found at https://www.live2d.com/eula/live2d-open-software-license-agreement_en.html.
 */

import { CubismDefaultParameterId } from '@framework/cubismdefaultparameterid';
import { CubismModelSettingJson } from '@framework/cubismmodelsettingjson';
import {
  BreathParameterData,
  CubismBreath
} from '@framework/effect/cubismbreath';
import { CubismEyeBlink } from '@framework/effect/cubismeyeblink';
import { ICubismModelSetting } from '@framework/icubismmodelsetting';
import { CubismIdHandle } from '@framework/id/cubismid';
import { CubismFramework } from '@framework/live2dcubismframework';
import { CubismMatrix44 } from '@framework/math/cubismmatrix44';
import { CubismUserModel } from '@framework/model/cubismusermodel';
import {
  ACubismMotion,
  BeganMotionCallback,
  FinishedMotionCallback
} from '@framework/motion/acubismmotion';
import { CubismMotion } from '@framework/motion/cubismmotion';
import { CubismExpressionMotion } from '@framework/motion/cubismexpressionmotion';
import { CubismMotionCurveTarget } from '@framework/motion/cubismmotioninternal';
import {
  CubismMotionQueueEntryHandle,
  InvalidMotionQueueEntryHandleValue
} from '@framework/motion/cubismmotionqueuemanager';
import { csmMap } from '@framework/type/csmmap';
import { csmRect } from '@framework/type/csmrectf';
import { csmString } from '@framework/type/csmstring';
import { csmVector } from '@framework/type/csmvector';
import {
  CSM_ASSERT,
  CubismLogError,
  CubismLogInfo
} from '@framework/utils/cubismdebug';

import * as LAppDefine from './lappdefine';
import { LAppPal } from './lapppal';
import { TextureInfo } from './lapptexturemanager';
import { LAppWavFileHandler } from './lappwavfilehandler';
import { CubismMoc } from '@framework/model/cubismmoc';
import { LAppDelegate } from './lappdelegate';
import { LAppSubdelegate } from './lappsubdelegate';

enum LoadStep {
  LoadAssets,
  LoadModel,
  WaitLoadModel,
  LoadExpression,
  WaitLoadExpression,
  LoadPhysics,
  WaitLoadPhysics,
  LoadPose,
  WaitLoadPose,
  SetupEyeBlink,
  SetupBreath,
  LoadUserData,
  WaitLoadUserData,
  SetupEyeBlinkIds,
  SetupLipSyncIds,
  SetupLayout,
  LoadMotion,
  WaitLoadMotion,
  CompleteInitialize,
  CompleteSetupModel,
  LoadTexture,
  WaitLoadTexture,
  CompleteSetup
}

/**
 * ユーザーが実際に使用するモデルの実装クラス<br>
 * モデル生成、機能コンポーネント生成、更新処理とレンダリングの呼び出しを行う。
 */
export class LAppModel extends CubismUserModel {
  /**
   * model3.jsonが置かれたディレクトリとファイルパスからモデルを生成する
   * @param dir
   * @param fileName
   */
  public loadAssets(dir: string, fileName: string): void {
    this._modelHomeDir = dir;

    fetch(`${this._modelHomeDir}${fileName}`)
      .then(response => response.arrayBuffer())
      .then(arrayBuffer => {
        const setting: ICubismModelSetting = new CubismModelSettingJson(
          arrayBuffer,
          arrayBuffer.byteLength
        );

        // ステートを更新
        this._state = LoadStep.LoadModel;

        // 結果を保存
        this.setupModel(setting);
      })
      .catch(error => {
        // model3.json読み込みでエラーが発生した時点で描画は不可能なので、setupせずエラーをcatchして何もしない
        CubismLogError(`Failed to load file ${this._modelHomeDir}${fileName}`);
      });
  }

  /**
   * model3.jsonからモデルを生成する。
   * model3.jsonの記述に従ってモデル生成、モーション、物理演算などのコンポーネント生成を行う。
   *
   * @param setting ICubismModelSettingのインスタンス
   */
  private setupModel(setting: ICubismModelSetting): void {
    this._updating = true;
    this._initialized = false;

    this._modelSetting = setting;

    // CubismModel
    if (this._modelSetting.getModelFileName() != '') {
      const modelFileName = this._modelSetting.getModelFileName();

      fetch(`${this._modelHomeDir}${modelFileName}`)
        .then(response => {
          if (response.ok) {
            return response.arrayBuffer();
          } else if (response.status >= 400) {
            CubismLogError(
              `Failed to load file ${this._modelHomeDir}${modelFileName}`
            );
            return new ArrayBuffer(0);
          }
        })
        .then(arrayBuffer => {
          this.loadModel(arrayBuffer, this._mocConsistency);
          this._state = LoadStep.LoadExpression;

          // callback
          loadCubismExpression();
        });

      this._state = LoadStep.WaitLoadModel;
    } else {
      LAppPal.printMessage('Model data does not exist.');
    }

    // Expression
    const loadCubismExpression = (): void => {
      if (this._modelSetting.getExpressionCount() > 0) {
        const count: number = this._modelSetting.getExpressionCount();

        for (let i = 0; i < count; i++) {
          const expressionName = this._modelSetting.getExpressionName(i);
          const expressionFileName =
            this._modelSetting.getExpressionFileName(i);

          fetch(`${this._modelHomeDir}${expressionFileName}`)
            .then(response => {
              if (response.ok) {
                return response.arrayBuffer();
              } else if (response.status >= 400) {
                CubismLogError(
                  `Failed to load file ${this._modelHomeDir}${expressionFileName}`
                );
                // ファイルが存在しなくてもresponseはnullを返却しないため、空のArrayBufferで対応する
                return new ArrayBuffer(0);
              }
            })
            .then(arrayBuffer => {
              const motion: ACubismMotion = this.loadExpression(
                arrayBuffer,
                arrayBuffer.byteLength,
                expressionName
              );

              if (this._expressions.getValue(expressionName) != null) {
                ACubismMotion.delete(
                  this._expressions.getValue(expressionName)
                );
                this._expressions.setValue(expressionName, null);
              }

              this._expressions.setValue(expressionName, motion);

              this._expressionCount++;

              if (this._expressionCount >= count) {
                this._state = LoadStep.LoadPhysics;

                // callback
                loadCubismPhysics();
              }
            });
        }
        this._state = LoadStep.WaitLoadExpression;
      } else {
        this._state = LoadStep.LoadPhysics;

        // callback
        loadCubismPhysics();
      }
    };

    // Physics
    const loadCubismPhysics = (): void => {
      if (this._modelSetting.getPhysicsFileName() != '') {
        const physicsFileName = this._modelSetting.getPhysicsFileName();

        fetch(`${this._modelHomeDir}${physicsFileName}`)
          .then(response => {
            if (response.ok) {
              return response.arrayBuffer();
            } else if (response.status >= 400) {
              CubismLogError(
                `Failed to load file ${this._modelHomeDir}${physicsFileName}`
              );
              return new ArrayBuffer(0);
            }
          })
          .then(arrayBuffer => {
            if (this._cancelled) return;
            try {
              this.loadPhysics(arrayBuffer, arrayBuffer.byteLength);

              this._state = LoadStep.LoadPose;

              // callback
              loadCubismPose();
            } catch (error) {
              if (this._cancelled) return;
              console.warn('[LAppModel] physics 加载被中断', error);
            }
          });
        this._state = LoadStep.WaitLoadPhysics;
      } else {
        this._state = LoadStep.LoadPose;

        // callback
        loadCubismPose();
      }
    };

    // Pose
    const loadCubismPose = (): void => {
      if (this._modelSetting.getPoseFileName() != '') {
        const poseFileName = this._modelSetting.getPoseFileName();

        fetch(`${this._modelHomeDir}${poseFileName}`)
          .then(response => {
            if (response.ok) {
              return response.arrayBuffer();
            } else if (response.status >= 400) {
              CubismLogError(
                `Failed to load file ${this._modelHomeDir}${poseFileName}`
              );
              return new ArrayBuffer(0);
            }
          })
          .then(arrayBuffer => {
            this.loadPose(arrayBuffer, arrayBuffer.byteLength);

            this._state = LoadStep.SetupEyeBlink;

            // callback
            setupEyeBlink();
          });
        this._state = LoadStep.WaitLoadPose;
      } else {
        this._state = LoadStep.SetupEyeBlink;

        // callback
        setupEyeBlink();
      }
    };

    // EyeBlink
    const setupEyeBlink = (): void => {
      if (this._modelSetting.getEyeBlinkParameterCount() > 0) {
        this._eyeBlink = CubismEyeBlink.create(this._modelSetting);
        this._state = LoadStep.SetupBreath;
      }

      // callback
      setupBreath();
    };

    // Breath
    const setupBreath = (): void => {
      this._breath = CubismBreath.create();

      const breathParameters: csmVector<BreathParameterData> = new csmVector();
      breathParameters.pushBack(
        new BreathParameterData(this._idParamAngleX, 0.0, 15.0, 6.5345, 0.5)
      );
      breathParameters.pushBack(
        new BreathParameterData(this._idParamAngleY, 0.0, 8.0, 3.5345, 0.5)
      );
      breathParameters.pushBack(
        new BreathParameterData(this._idParamAngleZ, 0.0, 10.0, 5.5345, 0.5)
      );
      breathParameters.pushBack(
        new BreathParameterData(this._idParamBodyAngleX, 0.0, 4.0, 15.5345, 0.5)
      );
      breathParameters.pushBack(
        new BreathParameterData(
          CubismFramework.getIdManager().getId(
            CubismDefaultParameterId.ParamBreath
          ),
          0.5,
          0.5,
          3.2345,
          1
        )
      );

      this._breath.setParameters(breathParameters);
      this._state = LoadStep.LoadUserData;

      // callback
      loadUserData();
    };

    // UserData
    const loadUserData = (): void => {
      if (this._modelSetting.getUserDataFile() != '') {
        const userDataFile = this._modelSetting.getUserDataFile();

        fetch(`${this._modelHomeDir}${userDataFile}`)
          .then(response => {
            if (response.ok) {
              return response.arrayBuffer();
            } else if (response.status >= 400) {
              CubismLogError(
                `Failed to load file ${this._modelHomeDir}${userDataFile}`
              );
              return new ArrayBuffer(0);
            }
          })
          .then(arrayBuffer => {
            this.loadUserData(arrayBuffer, arrayBuffer.byteLength);

            this._state = LoadStep.SetupEyeBlinkIds;

            // callback
            setupEyeBlinkIds();
          });

        this._state = LoadStep.WaitLoadUserData;
      } else {
        this._state = LoadStep.SetupEyeBlinkIds;

        // callback
        setupEyeBlinkIds();
      }
    };

    // EyeBlinkIds
    const setupEyeBlinkIds = (): void => {
      const eyeBlinkIdCount: number =
        this._modelSetting.getEyeBlinkParameterCount();

      for (let i = 0; i < eyeBlinkIdCount; ++i) {
        this._eyeBlinkIds.pushBack(
          this._modelSetting.getEyeBlinkParameterId(i)
        );
      }

      this._state = LoadStep.SetupLipSyncIds;

      // callback
      setupLipSyncIds();
    };

    // LipSyncIds
    const setupLipSyncIds = (): void => {
      const lipSyncIdCount = this._modelSetting.getLipSyncParameterCount();

      for (let i = 0; i < lipSyncIdCount; ++i) {
        this._lipSyncIds.pushBack(this._modelSetting.getLipSyncParameterId(i));
      }
      this._state = LoadStep.SetupLayout;

      // callback
      setupLayout();
    };

    // Layout
    const setupLayout = (): void => {
      const layout: csmMap<string, number> = new csmMap<string, number>();

      if (this._modelSetting == null || this._modelMatrix == null) {
        CubismLogError('Failed to setupLayout().');
        return;
      }

      this._modelSetting.getLayoutMap(layout);
      this._modelMatrix.setupFromLayout(layout);
      this._state = LoadStep.LoadMotion;

      // callback
      loadCubismMotion();
    };

    // Motion
    const loadCubismMotion = (): void => {
      this._state = LoadStep.WaitLoadMotion;
      this._model.saveParameters();
      this._allMotionCount = 0;
      this._motionCount = 0;
      const group: string[] = [];

      const motionGroupCount: number = this._modelSetting.getMotionGroupCount();

      // モーションの総数を求める
      for (let i = 0; i < motionGroupCount; i++) {
        group[i] = this._modelSetting.getMotionGroupName(i);
        this._allMotionCount += this._modelSetting.getMotionCount(group[i]);
      }

      // モーションの読み込み
      for (let i = 0; i < motionGroupCount; i++) {
        this.preLoadMotionGroup(group[i]);
      }

      // モーションがない場合
      if (motionGroupCount == 0) {
        this._state = LoadStep.LoadTexture;

        // 全てのモーションを停止する
        this._motionManager.stopAllMotions();

        this._updating = false;
        this._initialized = true;

        this.createRenderer();
        this.setupTextures();
        this.getRenderer().startUp(this._subdelegate.getGlManager().getGl());
      }
    };
  }

  /**
   * テクスチャユニットにテクスチャをロードする
   */
  private setupTextures(): void {
    // iPhoneでのアルファ品質向上のためTypescriptではpremultipliedAlphaを採用
    const usePremultiply = true;

    if (this._state == LoadStep.LoadTexture) {
      // テクスチャ読み込み用
      const textureCount: number = this._modelSetting.getTextureCount();

      for (
        let modelTextureNumber = 0;
        modelTextureNumber < textureCount;
        modelTextureNumber++
      ) {
        // テクスチャ名が空文字だった場合はロード・バインド処理をスキップ
        if (this._modelSetting.getTextureFileName(modelTextureNumber) == '') {
          console.log('getTextureFileName null');
          continue;
        }

        // WebGLのテクスチャユニットにテクスチャをロードする
        let texturePath =
          this._modelSetting.getTextureFileName(modelTextureNumber);
        texturePath = this._modelHomeDir + texturePath;

        // ロード完了時に呼び出すコールバック関数
        const onLoad = (textureInfo: TextureInfo): void => {
          this.getRenderer().bindTexture(modelTextureNumber, textureInfo.id);

          this._textureCount++;

          if (this._textureCount >= textureCount) {
            // ロード完了
            this._state = LoadStep.CompleteSetup;
            this._loadedAt = performance.now();
          }
        };

        // 読み込み
        this._subdelegate
          .getTextureManager()
          .createTextureFromPngFile(texturePath, usePremultiply, onLoad);
        this.getRenderer().setIsPremultipliedAlpha(usePremultiply);
      }

      this._state = LoadStep.WaitLoadTexture;
    }
  }

  /**
   * レンダラを再構築する
   */
  public reloadRenderer(): void {
    this.deleteRenderer();
    this.createRenderer();
    this.setupTextures();
  }

  /**
   * 更新
   */
  public update(): void {
    if (this._state != LoadStep.CompleteSetup) return;

    const deltaTimeSeconds: number = LAppPal.getDeltaTime();
    this._userTimeSeconds += deltaTimeSeconds;

    this._dragManager.update(deltaTimeSeconds);
    this._dragX = this._dragManager.getX();
    this._dragY = this._dragManager.getY();

    // モーションによるパラメータ更新の有無
    let motionUpdated = false;

    //--------------------------------------------------------------------------
    this._model.loadParameters(); // 前回セーブされた状態をロード

    // 必须在 loadParameters 之后：否则复位值会被上一帧保存的参数覆盖
    if (this._pendingParameterReset) {
      this._pendingParameterReset = false;
      this.resetVariantParameters();
    }
    if (this._motionManager.isFinished()) {
      // モーションの再生がない場合、待機モーションの中からランダムで再生する
      // ship_l2d 的初级行为播完后要求停留在最终姿态（不立刻回 idle），等次级触发
      if (!this._holdPose) {
        this.startRandomMotion(
          LAppDefine.MotionGroupIdle,
          LAppDefine.PriorityIdle
        );
      }
    } else {
      motionUpdated = this._motionManager.updateMotion(
        this._model,
        deltaTimeSeconds
      ); // モーションを更新
    }
    if (this._suppressTransitionBlack && motionUpdated) {
      // Param55 是 ougen_8 的“黑屏on”参数。初级动作实际更新的帧把它强制为 0，
      // 只屏蔽动作自带的黑屏转场；动作时间轴和姿态不变。
      this._model.setParameterValueById(
        CubismFramework.getIdManager().getId('Param55'),
        0
      );
    }
    this._model.saveParameters(); // 状態を保存
    //--------------------------------------------------------------------------

    // まばたき
    if (!motionUpdated) {
      if (this._eyeBlink != null) {
        // メインモーションの更新がないとき
        this._eyeBlink.updateParameters(this._model, deltaTimeSeconds); // 目パチ
      }
    }

    if (this._expressionManager != null) {
      this._expressionManager.updateMotion(this._model, deltaTimeSeconds); // 表情でパラメータ更新（相対変化）
    }

    // ドラッグによる変化
    // ドラッグによる顔の向きの調整
    this._model.addParameterValueById(this._idParamAngleX, this._dragX * 30); // -30から30の値を加える
    this._model.addParameterValueById(this._idParamAngleY, this._dragY * 30);
    this._model.addParameterValueById(
      this._idParamAngleZ,
      this._dragX * this._dragY * -30
    );

    // ドラッグによる体の向きの調整
    this._model.addParameterValueById(
      this._idParamBodyAngleX,
      this._dragX * 10
    ); // -10から10の値を加える

    // ドラッグによる目の向きの調整
    this._model.addParameterValueById(this._idParamEyeBallX, this._dragX); // -1から1の値を加える
    this._model.addParameterValueById(this._idParamEyeBallY, this._dragY);

    // 呼吸など
    if (this._breath != null) {
      this._breath.updateParameters(this._model, deltaTimeSeconds);
    }

    // 非 ougen_8 模型的官方 Gestures 状态机：每帧在运动/呼吸之后叠加规则贡献。
    // mode 1 覆盖，mode 2 叠加，mode 3 相乘；不存在的 "empty" 参数直接跳过。
    if (this._officialGestureContributions != null) {
      const grouped = new Map<string, Array<{ mode: number; value: number }>>();
      for (const contribution of this._officialGestureContributions()) {
        const name = contribution.parameter;
        if (!name) continue;
        let list = grouped.get(name);
        if (list == null) {
          list = [];
          grouped.set(name, list);
        }
        list.push({ mode: contribution.mode, value: contribution.value });
      }
      grouped.forEach((list, name) => {
        const id = CubismFramework.getIdManager().getId(name);
        const index = this._model.getParameterIndex(id);
        if (index < 0) return;
        let value = this._model.getParameterValueById(id);
        for (const contribution of list) {
          if (contribution.mode === 2) value += contribution.value;
          else if (contribution.mode === 3) value *= contribution.value;
          else value = contribution.value;
        }
        this._model.setParameterValueById(id, value);
      });
    }

    // 物理演算の設定
    if (this._physics != null) {
      this._physics.evaluate(this._model, deltaTimeSeconds);
    }

    // リップシンクの設定
    if (this._lipsync) {
      let value = 0.0; // リアルタイムでリップシンクを行う場合、システムから音量を取得して、0~1の範囲で値を入力します。

      this._wavFileHandler.update(deltaTimeSeconds);
      value = this._wavFileHandler.getRms();

      for (let i = 0; i < this._lipSyncIds.getSize(); ++i) {
        this._model.addParameterValueById(this._lipSyncIds.at(i), value, 0.8);
      }
    }

    // 待机跑稳 1 秒后抓一次基线：这是「看起来正常」的状态，
    // 之后切动作就往它复位（直接回 moc3 默认值可能让多套图层同时可见）
    if (
      this._baselineParams == null &&
      this._loadedAt > 0 &&
      performance.now() - this._loadedAt > 1000
    ) {
      this.captureBaseline();
    }

    // ポーズの設定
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

    this._model.update();
  }

  /**
   * 引数で指定したモーションの再生を開始する
   * @param group モーショングループ名
   * @param no グループ内の番号
   * @param priority 優先度
   * @param onFinishedMotionHandler モーション再生終了時に呼び出されるコールバック関数
   * @return 開始したモーションの識別番号を返す。個別のモーションが終了したか否かを判定するisFinished()の引数で使用する。開始できない時は[-1]
   */
  public startMotion(
    group: string,
    no: number,
    priority: number,
    onFinishedMotionHandler?: FinishedMotionCallback,
    onBeganMotionHandler?: BeganMotionCallback,
    loopMotion: boolean = false,
    fadeSeconds?: number,
    resetParameters: boolean = true
  ): CubismMotionQueueEntryHandle {
    this._motionSerial++;
    this._holdPose = false;
    // 启动新动作前先停掉旧动作：新动作可能是几 MB 的 json，加载期间旧动作还在写参数
    if (priority == LAppDefine.PriorityForce) {
      this._motionManager.stopAllMotions();
    }
    this._pendingParameterReset = resetParameters;

    if (priority == LAppDefine.PriorityForce) {
      this._motionManager.setReservePriority(priority);
    } else if (!this._motionManager.reserveMotion(priority)) {
      if (this._debugMode) {
        LAppPal.printMessage("[APP]can't start motion.");
      }
      return InvalidMotionQueueEntryHandleValue;
    }

    const motionFileName = this._modelSetting.getMotionFileName(group, no);

    // ex) idle_0
    const name = `${group}_${no}`;
    let motion: CubismMotion = this._motions.getValue(name) as CubismMotion;
    let autoDelete = false;

    /** 真正启动一个动作：设置交叉淡化、记录参数集合、复位标记、开始播放 */
    const startLoadedMotion = (
      target: CubismMotion,
      autoDel: boolean
    ): void => {
      if (target == null) {
        return;
      }
      // ship_l2d 的初级行为：播完一轮后保持循环，不自动回 idle/不关闭
      target.setLoop(loopMotion);
      target.setFadeInTime(fadeSeconds != null ? fadeSeconds : this._motionFadeSeconds);
      target.setFadeOutTime(fadeSeconds != null ? fadeSeconds : this._motionFadeSeconds);
      this._motionParamIds = this.collectMotionParameterIds(target);
      this._pendingParameterReset = resetParameters;
      this._motionManager.startMotionPriority(target, autoDel, priority);
    };

    if (motion == null) {
      fetch(`${this._modelHomeDir}${motionFileName}`)
        .then(response => {
          if (response.ok) {
            return response.arrayBuffer();
          } else if (response.status >= 400) {
            CubismLogError(
              `Failed to load file ${this._modelHomeDir}${motionFileName}`
            );
            return new ArrayBuffer(0);
          }
        })
        .then(arrayBuffer => {
          if (this._cancelled) return;
          motion = this.loadMotion(
            arrayBuffer,
            arrayBuffer.byteLength,
            null,
            onFinishedMotionHandler,
            onBeganMotionHandler,
            this._modelSetting,
            group,
            no
          );

          if (motion == null) {
            return;
          }

          motion.setEffectIds(this._eyeBlinkIds, this._lipSyncIds);
          autoDelete = true; // 終了時にメモリから削除

          // 首次加载：在这里真正启动（原版只在函数末尾同步调用一次，此时 motion 仍为 null）
          startLoadedMotion(motion, true);
        })
        .catch(() => {});
    } else {
      motion.setBeganMotionHandler(onBeganMotionHandler);
      motion.setFinishedMotionHandler(onFinishedMotionHandler);
    }

    //voice
    const voice = this._modelSetting.getMotionSoundFileName(group, no);
    if (voice.localeCompare('') != 0) {
      let path = voice;
      path = this._modelHomeDir + path;
      this._wavFileHandler.start(path);
    }

    if (this._debugMode) {
      LAppPal.printMessage(`[APP]start motion: [${group}_${no}`);
    }
    if (motion != null) {
      startLoadedMotion(motion, autoDelete);
      return 0;
    }

    // 首次加载是异步的，由上面的回调启动
    return InvalidMotionQueueEntryHandleValue;
  }

  /**
   * ランダムに選ばれたモーションの再生を開始する。
   * @param group モーショングループ名
   * @param priority 優先度
   * @param onFinishedMotionHandler モーション再生終了時に呼び出されるコールバック関数
   * @return 開始したモーションの識別番号を返す。個別のモーションが終了したか否かを判定するisFinished()の引数で使用する。開始できない時は[-1]
   */
  /** 设置动作交叉淡化时长（秒），0 表示硬切 */
  public setMotionFade(seconds: number): void {
    this._motionFadeSeconds = Math.max(0, seconds);
  }

  public getMotionFade(): number {
    return this._motionFadeSeconds;
  }

  public startRandomMotion(
    group: string,
    priority: number,
    onFinishedMotionHandler?: FinishedMotionCallback,
    onBeganMotionHandler?: BeganMotionCallback
  ): CubismMotionQueueEntryHandle {
    if (this._modelSetting.getMotionCount(group) == 0) {
      return InvalidMotionQueueEntryHandleValue;
    }

    const no: number = Math.floor(
      Math.random() * this._modelSetting.getMotionCount(group)
    );

    return this.startMotion(
      group,
      no,
      priority,
      onFinishedMotionHandler,
      onBeganMotionHandler
    );
  }

  /**
   * 引数で指定した表情モーションをセットする
   *
   * @param expressionId 表情モーションのID
   */
  /**
   * 运行时注册一个表情（素材没有 exp3 时用合成表情）
   */
  /**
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
   * 记录待机稳定后的参数与部件透明度，作为复位基线
   */
  private captureBaseline(): void {
    if (this._model == null) {
      return;
    }
    const params: Array<{ i: number; name: string; v: number }> = [];
    const count: number = this._model.getParameterCount();
    for (let i = 0; i < count; i++) {
      params.push({
        i,
        name: this._model.getParameterId(i).getString().s,
        v: this._model.getParameterValueByIndex(i),
      });
    }
    this._baselineParams = params;
  }

  /**
   * 把「变体参数」复位到默认值。
   * 碧蓝航线很多皮肤用匿名参数（ParamNNN）切换服饰/差分部件，这些参数会跨动作保留，
   * 不复位的话旧部件的位移会留着，看起来就是上一动作的贴图叠在新动作上。
   * 视线/呼吸/眨眼/口型这些每帧都会被重算的参数保持不动，避免脸上抽动。
   */
  /**
   * 收集某个动作会驱动的参数名（getParameterFadeInTime 对未驱动的参数返回 -1）
   */
  private collectMotionParameterIds(motion: CubismMotion): Set<string> {
    const ids = new Set<string>();
    if (motion == null || motion._motionData == null) {
      return ids;
    }
    // 曲线存在性不能用 getParameterFadeInTime() 判断：FadeInTime=-1 既表示曲线使用
    // 动作级淡化，也可能只是该参数没有曲线。直接读 motion 的 Parameter 曲线。
    const data = motion._motionData;
    for (let i = 0; i < data.curveCount; i++) {
      const curve = data.curves.at(i);
      if (curve == null) continue;
      if (curve.type !== CubismMotionCurveTarget.CubismMotionCurveTarget_Parameter) {
        continue;
      }
      ids.add(curve.id.getString().s);
    }
    return ids;
  }

  /**
   * 把「上一条动作留下、但新动作不会驱动」的参数复位。
   * 新动作自己会写的参数一律不碰，否则会出现部件飞走 / 图层错位。
   */
  public resetVariantParameters(): void {
    if (this._model == null) {
      return;
    }
    // 只碰匿名参数（ParamNNN）——它们才是服饰/差分开关；
    // 具名参数（ParamArm*、ParamBody*、ParamBrow* 等）是骨架姿态，复位会导致手臂错位/重复
    const anonymous = /^Param[0-9]+$/;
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

  /**
   * 模型是否已完成加载（贴图、动作、物理都就绪）
   */
  public isReady(): boolean {
    return this._state === LoadStep.CompleteSetup && this._initialized;
  }

  /**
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
    return { name: bestName, zone };
  }

  /**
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

  /** 官方 Gestures（非 ougen_8）每帧的参数贡献来源 */
  private _officialGestureContributions:
    | (() => Array<{ parameter: string; mode: number; value: number }>)
    | null = null;

  public setOfficialGestureContributions(
    source: (() => Array<{ parameter: string; mode: number; value: number }>) | null
  ): void {
    this._officialGestureContributions = source;
  }

  /**
   * 读取已加载动作某参数曲线的起始值（t=0）。
   * 用于状态 idle 首帧把手型参数同步到 idle 姿态，避免手在交叉淡化中晚出现。
   */
  public getMotionParameterStartValue(group: string, name: string): number | null {
    const motion = this._motions.getValue(`${group}_0`) as CubismMotion;
    if (motion == null || motion._motionData == null) {
      return null;
    }
    const data = motion._motionData;
    for (let i = 0; i < data.curveCount; i++) {
      const curve = data.curves.at(i);
      if (curve == null) continue;
      if (curve.type !== CubismMotionCurveTarget.CubismMotionCurveTarget_Parameter) {
        continue;
      }
      if (curve.id.getString().s !== name) continue;
      if (curve.baseSegmentIndex < 0 || curve.baseSegmentIndex >= data.segments.getSize()) {
        return null;
      }
      const segment = data.segments.at(curve.baseSegmentIndex);
      if (segment == null || segment.basePointIndex < 0 || segment.basePointIndex >= data.points.getSize()) {
        return null;
      }
      const point = data.points.at(segment.basePointIndex);
      return point == null ? null : point.value;
    }
    return null;
  }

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

  public setExpression(expressionId: string): void {
    const motion: ACubismMotion = this._expressions.getValue(expressionId);

    if (this._debugMode) {
      LAppPal.printMessage(`[APP]expression: [${expressionId}]`);
    }

    if (motion != null) {
      this._expressionManager.startMotion(motion, false);
    } else {
      if (this._debugMode) {
        LAppPal.printMessage(`[APP]expression[${expressionId}] is null`);
      }
    }
  }

  /**
   * ランダムに選ばれた表情モーションをセットする
   */
  public setRandomExpression(): void {
    if (this._expressions.getSize() == 0) {
      return;
    }

    const no: number = Math.floor(Math.random() * this._expressions.getSize());

    for (let i = 0; i < this._expressions.getSize(); i++) {
      if (i == no) {
        const name: string = this._expressions._keyValues[i].first;
        this.setExpression(name);
        return;
      }
    }
  }

  /**
   * イベントの発火を受け取る
   */
  public motionEventFired(eventValue: csmString): void {
    CubismLogInfo('{0} is fired on LAppModel!!', eventValue.s);
  }

  /**
   * 当たり判定テスト
   * 指定ＩＤの頂点リストから矩形を計算し、座標をが矩形範囲内か判定する。
   *
   * @param hitArenaName  当たり判定をテストする対象のID
   * @param x             判定を行うX座標
   * @param y             判定を行うY座標
   */
  public hitTest(hitArenaName: string, x: number, y: number): boolean {
    // 透明時は当たり判定無し。
    if (this._opacity < 1) {
      return false;
    }

    const count: number = this._modelSetting.getHitAreasCount();

    for (let i = 0; i < count; i++) {
      if (this._modelSetting.getHitAreaName(i) == hitArenaName) {
        const drawId: CubismIdHandle = this._modelSetting.getHitAreaId(i);
        return this.isHit(drawId, x, y);
      }
    }

    return false;
  }

  /**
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

  /** 按 drawable 名做命中测试。官方命中片大量是不可见的，所以这里不检查透明度。 */
  public hitTestById(drawableName: string, x: number, y: number): boolean {
    if (this._model == null || !drawableName) {
      return false;
    }
    const id = CubismFramework.getIdManager().getId(drawableName);
    return this.isHit(id, x, y);
  }

  /** 指定 drawable 的渲染顺序，越大越靠上 */
  public getDrawableRenderOrderByName(drawableName: string): number {
    if (this._model == null) {
      return -1;
    }
    const index = this._model.getDrawableIndex(
      CubismFramework.getIdManager().getId(drawableName)
    );
    if (index < 0) {
      return -1;
    }
    return this._model.getDrawableRenderOrders()[index];
  }

  /** 指定 drawable 的四边形顶点（模型局部坐标） */
  public getDrawableQuadByName(
    drawableName: string
  ): Array<{ x: number; y: number }> {
    const out: Array<{ x: number; y: number }> = [];
    if (this._model == null) {
      return out;
    }
    const index = this._model.getDrawableIndex(
      CubismFramework.getIdManager().getId(drawableName)
    );
    if (index < 0) {
      return out;
    }
    const count = this._model.getDrawableVertexCount(index);
    const verts = this._model.getDrawableVertexPositions(index);
    for (let i = 0; i < count; i++) {
      out.push({ x: verts[i * 2], y: verts[i * 2 + 1] });
    }
    return out;
  }

  public getDrawableOpacityByName(drawableName: string): number {
    if (this._model == null) {
      return 0;
    }
    const index = this._model.getDrawableIndex(
      CubismFramework.getIdManager().getId(drawableName)
    );
    return index < 0 ? 0 : this._model.getDrawableOpacity(index);
  }

  public getDrawableDebugInfo(drawableName: string): {
    index: number;
    parentPart: number;
    partId: string;
    partOpacity: number;
  } | null {
    if (this._model == null) {
      return null;
    }
    const index = this._model.getDrawableIndex(
      CubismFramework.getIdManager().getId(drawableName)
    );
    if (index < 0) {
      return null;
    }
    const parentPart = this._model.getDrawableParentPartIndex(index);
    return {
      index,
      parentPart,
      partId:
        parentPart >= 0
          ? this._model.getPartId(parentPart).getString().s
          : '',
      partOpacity:
        parentPart >= 0 ? this._model.getPartOpacityByIndex(parentPart) : 0,
    };
  }

  /** 调试：快照全部 drawable 的透明度与顶点包围盒（比较参数开关前后哪些 mesh 变化） */
  public getDrawableSnapshots(): Array<{
    id: string;
    opacity: number;
    minX: number;
    minY: number;
    maxX: number;
    maxY: number;
  }> {
    const out: Array<{ id: string; opacity: number; minX: number; minY: number; maxX: number; maxY: number }> = [];
    if (this._model == null) return out;
    const count = this._model.getDrawableCount();
    for (let i = 0; i < count; i++) {
      const id = this._model.getDrawableId(i).getString().s;
      const verts = this._model.getDrawableVertexPositions(i);
      let minX = 0, minY = 0, maxX = 0, maxY = 0;
      if (verts.length >= 2) {
        minX = maxX = verts[0];
        minY = maxY = verts[1];
        for (let j = 2; j < verts.length; j += 2) {
          if (verts[j] < minX) minX = verts[j];
          if (verts[j] > maxX) maxX = verts[j];
          if (verts[j + 1] < minY) minY = verts[j + 1];
          if (verts[j + 1] > maxY) maxY = verts[j + 1];
        }
      }
      out.push({
        id,
        opacity: this._model.getDrawableOpacity(i),
        minX, minY, maxX, maxY,
      });
    }
    return out;
  }

  public getParameterValueByName(name: string): number {
    if (this._model == null) {
      return 0;
    }
    return this._model.getParameterValueById(
      CubismFramework.getIdManager().getId(name)
    );
  }

  public getParameterMinimumByName(name: string): number {
    if (this._model == null) {
      return 0;
    }
    const index = this._model.getParameterIndex(
      CubismFramework.getIdManager().getId(name)
    );
    return index < 0 ? 0 : this._model.getParameterMinimumValue(index);
  }

  public getParameterMaximumByName(name: string): number {
    if (this._model == null) {
      return 0;
    }
    const index = this._model.getParameterIndex(
      CubismFramework.getIdManager().getId(name)
    );
    return index < 0 ? 0 : this._model.getParameterMaximumValue(index);
  }

  /** 精确播放某个动作组（用于官方触摸表里的 touch_idleN / touch_dragN） */
  public startMotionByName(
    group: string,
    priority: number = LAppDefine.PriorityForce,
    onFinishedMotionHandler?: FinishedMotionCallback,
    loopMotion: boolean = false,
    fadeSeconds?: number,
    resetParameters: boolean = true
  ): boolean {
    if (this._modelSetting == null || this._modelSetting.getMotionCount(group) <= 0) {
      return false;
    }
    this.startMotion(group, 0, priority, onFinishedMotionHandler, undefined, loopMotion, fadeSeconds, resetParameters);
    return true;
  }

  /** 读取动作时长（秒）。优先取缓存 motion 的 loopDuration，否则直接读 motion3.json 的 Meta.Duration */
  public async fetchMotionDuration(group: string): Promise<number> {
    if (this._modelSetting == null) return 0;
    const key = `${group}_0`;
    const cached = this._motions.getValue(key) as CubismMotion;
    if (cached) {
      return cached.getLoopDuration();
    }
    const fileName = this._modelSetting.getMotionFileName(group, 0);
    if (!fileName) return 0;
    try {
      const response = await fetch(`${this._modelHomeDir}${fileName}`);
      if (!response.ok) return 0;
      const json: any = await response.json();
      return Number(json?.Meta?.Duration) || 0;
    } catch {
      return 0;
    }
  }

  /** 每次 startMotion 递增，ship_l2d 用它判断主行为是否被外部动作打断 */
  public getMotionSerial(): number {
    return this._motionSerial;
  }

  /** 自动测试用：立即停止当前动作，便于逐条验证规则派发 */
  public stopMotions(): void {
    if (this._model == null) return;
    this._motionManager.stopAllMotions();
    this._motionSerial++;
  }

  /** 当前动作是否自带该参数的曲线（用于决定监听写参数会不会覆盖动画渐变） */
  public motionAnimatesParameter(name: string): boolean {
    if (this._motionParamIds == null) return false;
    return this._motionParamIds.has(name);
  }

  /** 自动测试用：模型里真实存在的参数名 / 动作组名 */
  public getParameterNameList(): string[] {
    const out: string[] = [];
    if (this._model == null) return out;
    const count = this._model.getParameterCount();
    for (let i = 0; i < count; i++) out.push(this._model.getParameterId(i).getString().s);
    return out;
  }

  /** 自动测试用：当前所有参数值快照 */
  public getParameterSnapshot(): Array<{ id: string; value: number }> {
    const out: Array<{ id: string; value: number }> = [];
    if (this._model == null) return out;
    const count = this._model.getParameterCount();
    for (let i = 0; i < count; i++) {
      out.push({ id: this._model.getParameterId(i).getString().s, value: this._model.getParameterValueByIndex(i) });
    }
    return out;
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
   * モーションデータをグループ名から一括でロードする。
   * モーションデータの名前は内部でModelSettingから取得する。
   *
   * @param group モーションデータのグループ名
   */
  public preLoadMotionGroup(group: string): void {
    for (let i = 0; i < this._modelSetting.getMotionCount(group); i++) {
      const motionFileName = this._modelSetting.getMotionFileName(group, i);

      // ex) idle_0
      const name = `${group}_${i}`;
      if (this._debugMode) {
        LAppPal.printMessage(
          `[APP]load motion: ${motionFileName} => [${name}]`
        );
      }

      fetch(`${this._modelHomeDir}${motionFileName}`)
        .then(response => {
          if (response.ok) {
            return response.arrayBuffer();
          } else if (response.status >= 400) {
            CubismLogError(
              `Failed to load file ${this._modelHomeDir}${motionFileName}`
            );
            return new ArrayBuffer(0);
          }
        })
        .then(arrayBuffer => {
          if (this._cancelled) return;
          const tmpMotion: CubismMotion = this.loadMotion(
            arrayBuffer,
            arrayBuffer.byteLength,
            name,
            null,
            null,
            this._modelSetting,
            group,
            i
          );

          if (tmpMotion != null) {
            tmpMotion.setEffectIds(this._eyeBlinkIds, this._lipSyncIds);

            if (this._motions.getValue(name) != null) {
              ACubismMotion.delete(this._motions.getValue(name));
            }

            this._motions.setValue(name, tmpMotion);

            this._motionCount++;
            if (this._motionCount >= this._allMotionCount) {
              this._state = LoadStep.LoadTexture;

              // 全てのモーションを停止する
              this._motionManager.stopAllMotions();

              this._updating = false;
              this._initialized = true;

              this.createRenderer();
              this.setupTextures();
              this.getRenderer().startUp(
                this._subdelegate.getGlManager().getGl()
              );
            }
          } else {
            // loadMotionできなかった場合はモーションの総数がずれるので1つ減らす
            this._allMotionCount--;
          }
        })
        .catch(() => {});
    }
  }

  /**
   * すべてのモーションデータを解放する。
   */
  public releaseMotions(): void {
    this._motions.clear();
  }

  /**
   * 全ての表情データを解放する。
   */
  public releaseExpressions(): void {
    this._expressions.clear();
  }

  /**
   * モデルを描画する処理。モデルを描画する空間のView-Projection行列を渡す。
   */
  public doDraw(): void {
    if (this._model == null) return;

    // キャンバスサイズを渡す
    const canvas = this._subdelegate.getCanvas();
    const viewport: number[] = [0, 0, canvas.width, canvas.height];

    this.getRenderer().setRenderState(
      this._subdelegate.getFrameBuffer(),
      viewport
    );
    this.getRenderer().drawModel();
  }

  /**
   * モデルを描画する処理。モデルを描画する空間のView-Projection行列を渡す。
   */
  public draw(matrix: CubismMatrix44): void {
    if (this._model == null) {
      return;
    }

    // 各読み込み終了後
    if (this._state == LoadStep.CompleteSetup) {
      matrix.multiplyByMatrix(this._modelMatrix);

      this.getRenderer().setMvpMatrix(matrix);

      this.doDraw();
    }
  }

  public async hasMocConsistencyFromFile() {
    CSM_ASSERT(this._modelSetting.getModelFileName().localeCompare(``));

    // CubismModel
    if (this._modelSetting.getModelFileName() != '') {
      const modelFileName = this._modelSetting.getModelFileName();

      const response = await fetch(`${this._modelHomeDir}${modelFileName}`);
      const arrayBuffer = await response.arrayBuffer();

      this._consistency = CubismMoc.hasMocConsistency(arrayBuffer);

      if (!this._consistency) {
        CubismLogInfo('Inconsistent MOC3.');
      } else {
        CubismLogInfo('Consistent MOC3.');
      }

      return this._consistency;
    } else {
      LAppPal.printMessage('Model data does not exist.');
    }
  }

  public setSubdelegate(subdelegate: LAppSubdelegate): void {
    this._subdelegate = subdelegate;
  }

  /**
   * コンストラクタ
   */
  public constructor() {
    super();

    this._modelSetting = null;
    this._modelHomeDir = null;
    this._userTimeSeconds = 0.0;

    this._eyeBlinkIds = new csmVector<CubismIdHandle>();
    this._lipSyncIds = new csmVector<CubismIdHandle>();

    this._motions = new csmMap<string, ACubismMotion>();
    this._expressions = new csmMap<string, ACubismMotion>();

    this._hitArea = new csmVector<csmRect>();
    this._userArea = new csmVector<csmRect>();

    this._idParamAngleX = CubismFramework.getIdManager().getId(
      CubismDefaultParameterId.ParamAngleX
    );
    this._idParamAngleY = CubismFramework.getIdManager().getId(
      CubismDefaultParameterId.ParamAngleY
    );
    this._idParamAngleZ = CubismFramework.getIdManager().getId(
      CubismDefaultParameterId.ParamAngleZ
    );
    this._idParamEyeBallX = CubismFramework.getIdManager().getId(
      CubismDefaultParameterId.ParamEyeBallX
    );
    this._idParamEyeBallY = CubismFramework.getIdManager().getId(
      CubismDefaultParameterId.ParamEyeBallY
    );
    this._idParamBodyAngleX = CubismFramework.getIdManager().getId(
      CubismDefaultParameterId.ParamBodyAngleX
    );

    if (LAppDefine.MOCConsistencyValidationEnable) {
      this._mocConsistency = true;
    }

    this._state = LoadStep.LoadAssets;
    this._expressionCount = 0;
    this._textureCount = 0;
    this._motionCount = 0;
    this._allMotionCount = 0;
    this._wavFileHandler = new LAppWavFileHandler();
    this._consistency = false;
  }

  private _paramOverrides = new Map<string, number>();

  private _motionSerial = 0;

  /** 为 true 时动作播完不自动回 idle，停在最终姿态等待下一次交互 */
  private _holdPose = false;

  /** 切皮肤后旧模型的异步动作加载不再落到新状态上 */
  private _cancelled = false;

  public cancelPendingLoads(): void {
    this._cancelled = true;
  }

  public setHoldPose(hold: boolean): void {
    this._holdPose = hold;
  }

  public isHoldingPose(): boolean {
    return this._holdPose;
  }

  /** ougen_8 初级动作播放期间，屏蔽动作自带的 Param55 黑屏 */
  private _suppressTransitionBlack = false;

  public setSuppressTransitionBlack(on: boolean): void {
    this._suppressTransitionBlack = on;
  }

  private _anchorY: Map<string, number> | null = null;

  /** 待机稳定后的「正确外观」基线：参数名 → 值，以及部件透明度 */
  private _baselineParams: Array<{ i: number; name: string; v: number }> | null = null;
  private _loadedAt = 0;


  private _pendingParameterReset = false;

  /** 动作交叉淡化时长（秒），0 = 硬切 */
  private _motionFadeSeconds = 0.4;

  /** 当前动作会驱动的参数名，复位时要跳过它们 */
  private _motionParamIds: Set<string> | null = null;

  private _subdelegate: LAppSubdelegate;

  _modelSetting: ICubismModelSetting; // モデルセッティング情報
  _modelHomeDir: string; // モデルセッティングが置かれたディレクトリ
  _userTimeSeconds: number; // デルタ時間の積算値[秒]

  _eyeBlinkIds: csmVector<CubismIdHandle>; // モデルに設定された瞬き機能用パラメータID
  _lipSyncIds: csmVector<CubismIdHandle>; // モデルに設定されたリップシンク機能用パラメータID

  _motions: csmMap<string, ACubismMotion>; // 読み込まれているモーションのリスト
  _expressions: csmMap<string, ACubismMotion>; // 読み込まれている表情のリスト

  _hitArea: csmVector<csmRect>;
  _userArea: csmVector<csmRect>;

  _idParamAngleX: CubismIdHandle; // パラメータID: ParamAngleX
  _idParamAngleY: CubismIdHandle; // パラメータID: ParamAngleY
  _idParamAngleZ: CubismIdHandle; // パラメータID: ParamAngleZ
  _idParamEyeBallX: CubismIdHandle; // パラメータID: ParamEyeBallX
  _idParamEyeBallY: CubismIdHandle; // パラメータID: ParamEyeBAllY
  _idParamBodyAngleX: CubismIdHandle; // パラメータID: ParamBodyAngleX

  _state: LoadStep; // 現在のステータス管理用
  _expressionCount: number; // 表情データカウント
  _textureCount: number; // テクスチャカウント
  _motionCount: number; // モーションデータカウント
  _allMotionCount: number; // モーション総数
  _wavFileHandler: LAppWavFileHandler; //wavファイルハンドラ
  _consistency: boolean; // MOC3一貫性チェック管理用
}
