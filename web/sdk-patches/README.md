# SDK 补丁

工程直接改了 Cubism SDK 的一处源码。SDK 若升级/重装，**必须重新应用**，否则「手臂重复」问题会回来。

## 补丁清单

### cubismmotion-partopacity.patch

- **文件**：`_sdk/sdk/CubismSdkForWeb-5-r.3/Framework/src/motion/cubismmotion.ts`
- **位置**：`ACubismMotion.doUpdateParameters()` 里处理 `PartOpacity` 曲线的那个循环
- **问题**：原版用 `model.getParameterIndex(curves.at(c).id)` 查「部件名」。部件 id 不在参数表里，
  永远返回 `-1`，于是整段曲线被 `continue` 跳过 —— **所有 PartOpacity 曲线从来没生效过**。
- **症状**：换装/差分靠部件透明度切换的模型，两套部件同时可见（例：`zhala_2` 两条手臂重叠）。
- **影响面**：全库 8371 个动作里有 1377 个带 PartOpacity 曲线。
- **修法**：改用 `getPartIndex` / `getPartOpacityByIndex` / `setPartOpacityByIndex`，并按 `fadeWeight` 混合。

## 如何重新应用

```powershell
python D:\Live2D\web\sdk-patches\apply-partopacity.py
```

脚本是幂等的：检测到 `partOpacityIndex` 就直接跳过。锚点不匹配时会拒绝执行并提示手动处理。

也可以手动 `git apply` 那份 `.patch`。改完必须重新构建：

```powershell
powershell -File D:\Live2D\web\rebuild.ps1
```

## 验证是否生效

```powershell
Select-String -Path "D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Framework\src\motion\cubismmotion.ts" -Pattern "partOpacityIndex"
```

或者跑一次 `D:\Live2D\tools\smoke-test-web.ps1`，里面会检查这个锚点。
