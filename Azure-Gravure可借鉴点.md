# Azure-Gravure（Unity 版）可借鉴点分析

参考仓库：https://github.com/bungaku-moe/Azure-Gravure（`dev` 分支，最后提交 2025-06-03，Cubism SDK 5-r.4）
项目自有代码只有 16 个文件，其余是 SDK。以下按「对我们网页版的价值」排序。

---

## 1. 全局 1 秒交叉淡化（价值最高）

`CharacterViewer.cs` L132-153：

```csharp
motionJson.Meta.FadeInTime = 1f;
motionJson.Meta.FadeOutTime = 1f;
fadeMotion.FadeInTime = 1f;
fadeMotion.FadeOutTime = 1f;
for (var i = 0; i < fadeMotion.ParameterFadeInTimes.Length; i++) {
    fadeMotion.ParameterFadeInTimes[i] = 1f;
    fadeMotion.ParameterFadeOutTimes[i] = 1f;
}
```

**它把所有动作的淡入淡出强制改成 1 秒**，所以 Unity 版切动作是平滑过渡。

我们实测的数据：

```
动作文件总数 8371，FadeIn/FadeOut 都为 0 的：8371（100%）
```

也就是说碧蓝航线的动作素材**全部是硬切**，我们的网页版切换动作也是硬跳。这是两边观感差距最大的地方。

**可行性**：Cubism Web SDK 有 `setFadeInTime()` / `setFadeOutTime()`，在 `loadMotion` 之后调用即可：

```ts
motion.setFadeInTime(0.4);
motion.setFadeOutTime(0.4);
```

注意：加了淡化后，旧动作在淡出期间会继续写 PartOpacity；PartOpacity 的 bug 已经修好，理论上安全，但需要实测那几个换装皮肤（`zhala_2`、`ougen_8`）。

---

## 2. 动作分层（LayerCount = 3）

`CharacterViewer.cs` L72：`MotionController.LayerCount = 3`，随后：

```csharp
PlayMotion("effect", WrapMode.Loop, 2);   // 背景特效层
PlayMotion("login",  WrapMode.Once, 0, QueueMode.CompleteOthers, onAnimationEnd: () => AllowInteraction = true);
PlayMotion("idle",   WrapMode.Loop, 0, QueueMode.CompleteOthers);
```

分层让它能**同时**播「背景特效 + 登场 + 待机」。

**可行性**：Web SDK 每个模型只有一条 `CubismMotionManager`，要做真正的分层需要自己按参数做加权混合，改动较大。**暂时建议跳过**，但可以做一个简化版：`effect` 组单独用一个 manager，只在空闲时循环、且只写自己涉及的参数（用我们已有的 `collectMotionParameterIds` 思路做参数隔离）。

---

## 3. 登场动画期间禁用交互

`CharacterViewer.cs` L55、L240：`AllowInteraction` 初始为 false，login 播完才置 true；`Touch.cs` 里 `if (!CharacterViewer.AllowInteraction) return;`。

我们现在是加载完立刻可点。**建议照做**：login 播放期间忽略点击，避免「刚切过来就被点掉」。

---

## 4. 热区映射与我们一致（可放心）

`CharacterViewer.cs` L195-209：

```csharp
case "TouchBody":   PlayData.Add("touch_body", "touch");      break;
case "TouchHead":   PlayData.Add("touch_head", "headtouch");  break;
case "TouchSpecial":PlayData.Add("touch_special", "touch2");  break;
```

和我们的 `rename_by_action.py` 映射表完全相同，`_touchAreas = { TouchBody, TouchHead, TouchSpecial }` 也与注入的三个热区一致。

---

## 5. 模型字段兜底注入

`CharacterViewer.cs` L40-52 强制补全了 `DisplayInfo`、`Moc`、`Physics`、`Pose` 四个字段，其中特别的是：

```csharp
ModelJson.FileReferences.Pose = $"{baseModelName}.pose3.json";
```

**核查结果**：本地 271 套里 **没有任何 pose3.json**，`Pose` 全为 null，所以这条对我们无用。
`cdi3.json` 有 109 套存在，但它只是部件显示名，没有行为影响 —— 也不用处理。

结论：我们只注入 `HitAreas` 是够的。

---

## 6. 皮肤筛选依据

`MainControl.cs` L68-72 用皮肤 `tag` 含 `"live2d"` 来筛；我们用 `l2d_animations` 非空。两者结论一致，可作为交叉验证。

---

## 7. 不需要照搬的部分

| 代码 | 原因 |
|---|---|
| `WebRequestHelper.GetTextData()` 里 `while(!done) Thread.Sleep(1)` | 主线程阻塞轮询，反模式 |
| `FixAnimationEvent.cs` | 绕 Unity `AnimationEvent` 的 InstanceId 报错的 workaround |
| `CubismMaskController` / `MaskTexture` | Web SDK 渲染器自带遮罩处理，我们没遇到问题 |
| `AnimationEvent` 时间轴绑语音 | 我们按「动作组 ↔ 语音文件」绑定，对碧蓝航线已足够 |

---

## 落地建议（按性价比）

| 优先级 | 动作 | 预期收益 | 工作量 |
|---|---|---|---|
| P1 | 动作切换加 0.4s 交叉淡化（可开关） | 观感提升最明显，接近 Unity 版 | 小（`lappmodel.ts` 两行 + 配置） |
| P2 | 登场动画期间禁用点击 | 避免刚切皮肤就被点掉 | 小（skins.ts 一个标志） |
| P3 | `effect` 组简化分层 | 待机时有特效背景 | 中 |
| — | 其余不适用 | | |
