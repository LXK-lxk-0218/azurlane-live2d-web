"""P1：动作交叉淡化 + 修一个真 bug。

发现：startMotion 里动作首次加载走 fetch().then()，但真正启动播放的
startMotionPriority 是同步调用的，此时 motion 还是 null —— 于是「第一次点某个动作没反应，
第二次才播」。顺手修掉，并把淡化设置统一放到真正启动的地方。
"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src\lappmodel.ts"

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

ok = True


def sub(old, new, label):
    global text, ok
    if new in text:
        print(f"  {label}: 已存在")
        return
    if old not in text:
        print(f"  {label}: !! 锚点缺失")
        ok = False
        return
    text = text.replace(old, new, 1)
    print(f"  {label}: 完成")


# 1) 注入统一启动逻辑
sub(
    """    if (motion == null) {
      fetch(`${this._modelHomeDir}${motionFileName}`)""",
    """    /** 真正启动一个动作：设置交叉淡化、记录参数集合、复位标记、开始播放 */
    const startLoadedMotion = (
      target: CubismMotion,
      autoDel: boolean
    ): void => {
      if (target == null) {
        return;
      }
      target.setFadeInTime(this._motionFadeSeconds);
      target.setFadeOutTime(this._motionFadeSeconds);
      this._motionParamIds = this.collectMotionParameterIds(target);
      this._pendingParameterReset = true;
      this._motionManager.startMotionPriority(target, autoDel, priority);
    };

    if (motion == null) {
      fetch(`${this._modelHomeDir}${motionFileName}`)""",
    "统一启动函数",
)

# 2) 异步加载完成后真正播放（原代码只是缓存，没启动）
sub(
    """          motion.setEffectIds(this._eyeBlinkIds, this._lipSyncIds);
          autoDelete = true; // 終了時にメモリから削除
        });""",
    """          motion.setEffectIds(this._eyeBlinkIds, this._lipSyncIds);
          autoDelete = true; // 終了時にメモリから削除

          // 首次加载：在这里真正启动（原版只在函数末尾同步调用一次，此时 motion 仍为 null）
          startLoadedMotion(motion, true);
        });""",
    "异步启动修复",
)

# 3) 已缓存的动作用同一套启动逻辑
sub(
    """    // 记录这个动作会驱动的参数，复位时跳过它们
    this._motionParamIds = this.collectMotionParameterIds(motion);
    this._pendingParameterReset = true;

    return this._motionManager.startMotionPriority(
      motion,
      autoDelete,
      priority
    );""",
    """    if (motion != null) {
      startLoadedMotion(motion, autoDelete);
      return 0;
    }

    // 首次加载是异步的，由上面的回调启动
    return InvalidMotionQueueEntryHandleValue;""",
    "同步启动改用统一函数",
)

# 4) 淡化秒数字段 + setter
sub(
    "  private _pendingParameterReset = false;",
    """  private _pendingParameterReset = false;

  /** 动作交叉淡化时长（秒），0 = 硬切 */
  private _motionFadeSeconds = 0.4;""",
    "淡化字段",
)

sub(
    "  public startRandomMotion(",
    """  /** 设置动作交叉淡化时长（秒），0 表示硬切 */
  public setMotionFade(seconds: number): void {
    this._motionFadeSeconds = Math.max(0, seconds);
  }

  public getMotionFade(): number {
    return this._motionFadeSeconds;
  }

  public startRandomMotion(""",
    "淡化接口",
)

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("done" if ok else "PARTIAL")
sys.exit(0 if ok else 1)
