# Azure Gravure Web（碧蓝航线 Live2D 网页查看器）

参考 [clam314/bd2web](https://github.com/clam314/bd2web) 的「静态站点 + 官方播放器 + 数据表」思路，
把 Unity 工程换成了浏览器里跑的 Cubism 查看器。

## 和 bd2web 的对照

| bd2web（棕色尘埃2） | 本项目（碧蓝航线） |
|---|---|
| Spine 资源 | Cubism（`.moc3` + `.model3.json` + `motion3.json` + `physics3.json`） |
| `spine-player-4.1.56.js` | **Live2D Cubism SDK for Web 5-r.3**（`Core/live2dcubismcore.js` + `CubismWebFramework`） |
| `data/*.json` 数据表 | `D:\Live2D\skins.manifest.json` |
| `characters/`、`audio/` | `AzurLaneLive2D\Live2D\<皮肤>\`、`VoicesByAction\<皮肤>\` |
| 纯静态、GitHub Pages | 纯静态，但**必须本地起 HTTP 服务**（素材 9.4 GB，浏览器不允许 file:// 读） |

## 目录

## 界面布局（仿 bd2web）

布局照 [clam314/bd2web](https://clam314.github.io/bd2web/) 的抽屉式设计：

```
┌────────────────────────────────────────────┐
│                                            │
│            模型（全屏 canvas）              │
│                                            │
│ ▌← 左边缘 16px 感应区，鼠标碰到拉出抽屉      │
└────────────────────────────────────────────┘
   ┌─────────────── 320px 抽屉 ───────────────┐
   │ AZURE GRAVURE                 ×         │
   │ [搜索角色 / 皮肤]        [随机]           │
   │ 角色 · 皮肤名（中文/原文可切）            │
   │ ┌ 列表（271 套，可滚动）┐                 │
   │ 动作  [idle][login][touch_head]…         │
   │ 语音  [login][detail][main_1]…           │
   │ 左边缘悬停呼出菜单 · 双击画面全屏          │
   └──────────────────────────────────────────┘
```

- 抽屉默认收起，**鼠标移到屏幕最左边 16px** 自动滑出；移开 350ms 后自动收起，也可点 `×`。
- 收紧状态左侧有一条 4×72 的竖条提示（`#handle`），点它也能打开。
- **随机**按钮随机换一套皮肤；`?model=lingbo` 可指定初始皮肤。
- **双击画面**切换全屏。
- 加载失败时底部弹出 toast（`#error-toast`），首次进入会有一次操作提示。

用的就是 bd2web 的配色和尺寸：`--bg #0b0d12`、`--panel rgba(22,25,33,.92)`、
`--accent #6aa6ff`、抽屉 320px、`translateX(-100%)` + `cubic-bezier(.22,1,.36,1)` 0.28s。

```
D:\Live2D\web\
├─ site\                      ← 已构建好的站点（1.5 MB，只有代码 + Cubism Core）
│  ├─ index.html
│  ├─ assets\index-*.js
│  └─ Core\live2dcubismcore.js
├─ _sdk\sdk\CubismSdkForWeb-5-r.3\   ← 官方 SDK（源码，勿删，重建要用）
│  ├─ Core\                  live2dcubismcore.js（Cubism 5 核心，支持 moc3 v1–v5）
│  ├─ Framework\             CubismWebFramework 源码
│  └─ Samples\TypeScript\Demo\  改造后的 Demo（就是我们的查看器）
├─ patch_demo.py             把 Demo 改成碧蓝航线查看器（可重复执行，幂等）
├─ fix_demo.py / fix_base.py 构建修复（重复方法、相对 base 路径）
└─ 启动网页版.bat            起服务器 + 打开浏览器
```

## 启动

双击 `D:\Live2D\web\启动网页版.bat`

或手动：

```powershell
cd D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo
npm run build                      # 改过代码才需要
python -m http.server 8080 --bind 127.0.0.1 --directory D:\Live2D
# 浏览器打开 http://127.0.0.1:8080/web/site/
```

## 怎么实现的（改了什么）

1. `lappdefine.ts`
   - `ResourcesPath` → `/AzurLaneLive2D/Live2D/`（模型按 `<资源名>/<资源名>.model3.json` 取，正好和素材目录一致）
   - 动作组 `MotionGroupIdle` → `idle`、`MotionGroupTapBody` → `touch_body`（碧蓝航线用小写动作名）
   - 热区名 → `TouchHead` / `TouchBody`
   - `ModelDir` 清空，运行时由 `skins.ts` 从 `skins.manifest.json` 填充
2. `lapplive2dmanager.ts`：`changeScene` 改公开，便于外部切换皮肤
3. `lappsubdelegate.ts` / `lappdelegate.ts`：暴露 `getLive2DManager()`，供 UI 调用
4. 新增 `skins.ts`：拉 `skins.manifest.json` → 渲染左侧皮肤列表（可搜索）→ 点击切皮肤并播 `login.ogg`
5. `index.html`：加了左侧面板样式
6. `vite.config.mts`：`base: './'`，这样站点放在 `/web/site/` 子路径下也能加载资源

## 已知限制

- **必须走 HTTP**（`python -m http.server` 即可），双击 `index.html` 用 `file://` 打开会因跨域读不到模型。
- 语音面板已有（见下），但还没有「音量 / 循环 / 打断」这些细节控制。
- 模型大小/位置沿用 Demo 的 `ViewScale = 1.0`，个别皮肤可能偏大或偏小，可改 `lappdefine.ts` 再 `npm run build`。
- 271 套素材共 9.4 GB，**不适合放 GitHub Pages**；要公开部署得先挑一个子集并压缩贴图。
- Cubism SDK 采用 Live2D 的许可（个人/小规模免费，商用需另购）；素材版权归蛮啾/勇仕/悠星，仅供本地学习。

## 热区与动作按钮（已实现）

### 像游戏一样互动（已实现）

| 互动 | 实现 |
|---|---|
| 视线跟随鼠标 | `pointermove` 归一化到 [-1,1] 后调用 `LAppDelegate…getLive2DManager().onDrag(nx, ny)`，复用 Demo 的 `ParamAngleX/Y/Z` 与 `ParamBodyAngleX`；鼠标移出窗口回正 `onDrag(0,0)`，33ms 节流 |
| 待机台词 | 22–40 秒随机抽一条非主线语音播放（`main_*` / `login` / `touch_*` 排除），抽屉里有「待机台词」开关 |
| 连点保护 | `onTap` 里 500ms 内的重复点击忽略，避免动作被反复打断 |
| 拖拽 | 框架自带：按住拖动 → 角度参数变化 → 松手回弹 |
| 点击热区 | TouchSpecial / TouchHead / TouchBody → 动作 + 语音 |

### 台词气泡

数据来自本地语音索引（`voice-tools/index.sqlite3` 的 `voice_lines` + `voice_texts`），
用 `tools/build_voice_texts.py` 生成 `D:\Live2D\voice-texts.json`：

```
271/271 套皮肤、3328 条台词、中/日双语，853 KB
```

播放任何语音（点击热区、动作按钮、待机台词）时，画面底部浮出台词；
抽屉底部有「文本 中文 / 日本語 / 关闭」开关，气泡按字数停留 2.6–9 秒后淡出。

### 背景与 BGM

- `#bg` 是一层 CSS 径向渐变（`#1c2436 → #0e1219 → #08090d`），并把 Cubism 的
  `gl.clearColor` 从 `(0,0,0,1)` 改成 `(0,0,0,0)`，canvas 变透明后背景才露得出来。
- 抽屉底部 **BGM** 按钮：优先播 `web/site/bgm/bgm.mp3` 或 `bgm.ogg`（放进去就生效）；
  没有文件时退化成 WebAudio 环境垫音（A2/E3/A3 三个正弦 + 低通 + 0.06Hz LFO），默认关闭。

**已内置一段自制 BGM**：`web/site/bgm/bgm.ogg`（220 KB，60 秒无缝循环，44.1 kHz 立体声，
Am9 → Fmaj7 → Cmaj7 → G6 铺底 + 五声音阶铃音）。由 `tools/make_bgm.py` 用 numpy 合成，
没有任何版权问题；想换曲直接把同名文件覆盖即可（mp3/ogg 都支持）。

### 换装转场

切皮肤时 `#transition` 遮罩瞬间铺满再 0.22s 淡出（`flashTransition()`），
避免模型「啪」地替换。

### 表情切换

⚠️ **271 套素材的 `model3.json` 里 `Expressions` 全是空的**，没有 exp3 文件可切。
所以改成**运行时合成表情**：用 `CubismExpressionMotion.create()` 注入参数覆盖，
提供 `默认 / 笑颜 / 惊讶 / 害羞` 四个下拉项。

参数覆盖率（271 套）：`ParamMouthForm` 260、`ParamEyeLOpen` 264、`ParamBrowLY` 208、`ParamCheek` 216，
缺哪个参数就是该部分不生效，不会报错。

### 长按 / 滑动

| 手势 | 触发 |
|---|---|
| 在画布上**按住 600ms** 且位移 < 12px | 按住期间直接触发 `touch_special` 动作 + 语音（不用等松手） |
| 快速横滑（< 800ms、位移 > 80px、横向占优） | 右滑 → `main_1`，左滑 → `main_2` |

实现细节：`pointerdown` 起一个 600ms 定时器，期间位移超过 12px 就取消（判定为拖动/滑动）；
长按已触发过的这次操作在 `pointerup` 里不再判定滑动；`pointercancel` 会清理状态并回弹部位形变。

### 点击部位区分

点模型时的判定顺序：

1. **三个标准热区**（`TouchHead` / `TouchBody` / `TouchSpecial`）—— 精确命中，分别播 `touch_head` / `touch_body` / `touch_special`；
2. 没命中时走 **任意部位兜底**：`LAppModel.hitTestParts()` 遍历全部 drawable（跳过不可见、透明度 < 0.4 的），
   取渲染顺序最高的命中项，按它的平均高度分区：

| 归一化高度 | 区域 | 触发 |
|---|---|---|
| > 0.70 | 头部 | `touch_head` |
| 0.45 – 0.70 | 胸部 | `touch_special` |
| < 0.45 | 身体 | `touch_body` |

Console 会打印命中了哪块 mesh：

```
[APP]part: ArtMesh123 (chest) -> touch_special
```

注意这是**几何启发式**：游戏真正的逐部位规则在 `ship_l2d.json` 里，但只有约 20 套皮肤引用它，
且键值与船 id 对不上（101..2506），所以没做数据驱动版本。

### 陀螺仪跟随

抽屉底部 **陀螺仪** 按钮：

- iOS 13+ 会先走 `DeviceOrientationEvent.requestPermission()`（必须在点击手势里）；
- 监听 `deviceorientation`，`gamma / 30` → 左右，`(beta - 45) / 30` → 前后，再调 `onDrag(nx, ny)`；
- 开启后鼠标跟随会暂停（避免两套输入打架），按钮变蓝表示生效；
- 桌面浏览器没有陀螺仪，点了会提示不支持。

### 缩放

| 操作 | 效果 |
|---|---|
| 鼠标滚轮（在画布上） | 以视图中心缩放，每格 ×1.12 / ÷1.12，范围 0.6×–3.5× |
| 双击画布 | 切换全屏 |
| **Ctrl + 双击画布** | 缩放复位到 1.0× |
| `F` 键 | 也能切全屏 |

实现：`LAppView` 里加了 `_zoom` 字段，矩阵构建时用 `ViewScale * _zoom`，
`setZoom()` 会重跑一次 `initialize()` 重建视图矩阵（只重算矩阵，不会重复创建 sprite）。
放大超过贴图分辨率时会看出糊，正好可以用来对比不同皮肤的贴图精度。

### 逐部位参数反馈

游戏里「摸不同部位有不同形变」靠的是**模型自带的参数**，不是外部配置：

```
271 套模型里：touch_drag* 参数 118 套、Paramtouch* 54 套
（而船的 ship_l2d 配置在 271 套里只有约 20 套带 id，属于历史遗留，覆盖太少）
```

所以实现方式：加载模型后扫描所有参数名，命中 `touch_drag*` / `Paramtouch*` 的收集起来
（连每个参数的 min/max），拖动时按位移写入覆盖值，松手后 260ms 内回弹到静止值。
覆盖值写在 `_model.update()` 之前，才不会被动作/物理覆盖。

| 项 | 说明 |
|---|---|
| 开关 | 抽屉里的「拖动形变」，默认开 |
| 映射 | 偶数下标参数跟水平位移、奇数跟垂直位移，幅度取该参数范围的 40%（官方逐部位配置拿不到，这是近似） |
| 覆盖范围 | 只在拖动时生效，松手立即回弹，不影响待机 |

**动作按钮**：左侧面板在皮肤列表下方，会自动列出当前模型 `model3.json` 里的所有动作组
（`idle / login / effect / touch_body / touch_head / touch_special / main_1..3 / home / mail / mission / mission_complete / complete / wedding`），
点一下用 `PriorityForce` 优先级播放。

**热区**：碧蓝航线的 `model3.json` 本身没有 `HitAreas`，查看器在加载前会把三个命中区注入 JSON 再交给
`CubismModelSettingJson`：

```json
"HitAreas": [
  { "Name": "TouchHead",    "Id": "TouchHead" },
  { "Name": "TouchBody",    "Id": "TouchBody" },
  { "Name": "TouchSpecial", "Id": "TouchSpecial" }
]
```

点击画布时按 **TouchSpecial → TouchHead → TouchBody** 顺序做三角形命中检测，命中后分别播放
`touch_special / touch_head / touch_body`，并同时播放 `VoicesByAction\<皮肤>\<动作名>.ogg`。
可在浏览器 Console 看到命中的调试日志（`DebugLogEnable = true`）：

```
[APP]hit area: [TouchHead] -> touch_head
```

已核对全部 271 套 `.moc3`，`TouchHead / TouchBody / TouchSpecial` 三个 drawable **都存在**（各 271/271），
所以每套皮肤都能命中。

## 语音面板与动作绑定（已实现）

左侧面板最下面是该皮肤的语音列表（数据来自 `skins.manifest.json` 的 `voiceFiles`，
由 `voice-tools/build_manifest.py` 从 `VoicesByAction\<皮肤>\` 生成，271 套共 3328 条）。

用法：

1. **点语音 chip** → 试听（再点一次取消选中）。
2. 选中后**点任意动作按钮** → 把这条语音绑定到该动作，按钮变成 `动作 ▸ 语音`（黄色描边），并立即播放。
3. **解绑**：先点一下该动作已绑定的那条语音（选中它），再点该动作按钮即可解除绑定。
4. 点模型热区时：优先播绑定的语音，没绑定就播同名的 `<动作名>.ogg`（如 `touch_head.ogg`）。

绑定关系存在 `localStorage['azuregravure.voiceBindings.v1']`，按皮肤分开保存，刷新不丢。
清除方式：浏览器控制台执行 `localStorage.removeItem('azuregravure.voiceBindings.v1')`。

**切皮肤会立刻掐掉上一个角色的语音**：`selectSkin()` 第一步就调用 `stopVoice()`
（`pause()` + `currentTime = 0` + `removeAttribute('src')` + `load()`），
然后再加载新皮肤，避免旧语音串场。

**login 语音会等模型就绪再播**：切皮肤是异步加载（model3.json → moc3 → 贴图），
如果立刻播 `login.ogg`，声音会先于画面出现。现在改成轮询 `LAppModel.isReady()`
（`_state === LoadStep.CompleteSetup`）后再播放，最多等 6 秒。

### 动作与语音的时长关系（数据实测）

1692 组「动作 + 同名词条语音」的对比：

| 指标 | 数值 |
|---|---|
| 平均动作时长 | 11.73 s |
| 平均语音时长 | 10.58 s |
| 两者差 ≤ 2 s | 1149 组（67%） |
| 语音比动作短 > 2 s | 442 组 |
| 语音比动作长 > 2 s | 101 组 |

极端例子：`linuo_3` 的 login 动作 24.27 s 而语音只有 2.97 s；
`aersasi_3` 的 touch_head 动作 6.28 s 而语音 22.38 s。

这是**素材本身**的差异（动作与语音是两套独立资源，动作常带循环/镜头调度），
不是播放器 bug；游戏里也是语音播完继续播动作。若想让观感更整齐，可选的调整：

- 语音播完后停住动作（`onFinishedMotionHandler`）；
- 或者反过来：动作结束时打断语音。

事件流：

```
点画布热区 → lapplive2dmanager.onTap
           → 命中 TouchSpecial/TouchHead/TouchBody
           → 播动作 + 派发 window CustomEvent('azuregravure:voice', {group})
           → skins.ts 查绑定表 → 播放对应 ogg
```

## 下一步可加

- 动作按钮组（15 个动作逐个播）
- 热区点击 → `touch_body / touch_head / touch_special`（用 `moc3` 的 drawable 名做命中检测）
- 语音键面板（读 `VoicesByAction` 目录列表，点击播放）
- 深色背景 / 透明背景切换、全屏、截图

### 中文 / 原文名称

抽屉底部有「中文名」开关（默认开，选择记在 `localStorage['azuregravure.zhNames']`）：

- 开：列表与标题显示 `俾斯麦 · 铁血的辉光`
- 关：显示原文 `Bismarck · Beacon of the Iron Blood`

中文名由 `tools/build_zh_names.py` 写进 `skins.manifest.json` 的 `shipZh` / `skinZh`：

- 角色名来自语音索引 `characters.name_zh`（`name_en` 对齐）；
- 皮肤名来自 CN `ship_skin_template` 的 `name`；
- `{namecode:435}` 这类占位符会替换成中文船名，基础皮肤（原文 Default）显示「默认」。

覆盖率：角色名 271/271，皮肤名 249/271（个别新皮肤在 CN 表里还没有名字，回落原文）。

### 一键更新（抽屉里的「更新素材」）

抽屉底部有 **更新素材** 按钮，点一下就跑完整流水线，并在弹窗里实时显示进度：

```
拉取模型仓库 → 拉取模型文件(LFS) → 重建皮肤映射 → 抓取语音 → 校验语音
→ 生成动作名副本 → 重建清单 → 重建台词 → 补中文名 → 重建网页
```

实现：`web/serve.py` 在静态服务之外提供了两个接口

| 接口 | 作用 |
|---|---|
| `POST /api/update` | 启动流水线（`?offline=1` 跳过 git 拉取，只重建本地数据与网页） |
| `GET /api/update/status` | 返回 `running / step / total / label / log / ok` |

页面每 1.2 秒轮询一次，进度条 + 日志实时刷新；**完成后自动把「中文名」打开**
（`localStorage['azuregravure.zhNames']='on'`）并重新拉取 `skins.manifest.json` 刷新列表。

> 所以必须用 `启动网页版.bat` 启动（它跑的是 `serve.py`）。
> 用 `python -m http.server` 启动的话，页面上点按钮会提示「当前服务没有更新接口」。

### 动作切换残留部件（已修复）

**现象**：部分皮肤点了动作 A 再点动作 B，A 露出来的贴图（换装/特效部件）不消失，叠在 B 上面。

**原因**：碧蓝航线的 `motion3.json` 里有 **1377 / 8371 个动作带 `PartOpacity` 曲线**，
用来控制部件显隐（换装、特效、差分）。Cubism Web 框架的 `saveParameters / loadParameters`
只保存*参数*，**部件透明度会跨动作保留**，所以 A 把某个部件设成可见后，B 若没碰这个部件，
它就一直是可见的。

**修复**（`lappmodel.ts`）：

1. 贴图全部加载完成（`LoadStep.CompleteSetup`）时，快照一份所有部件的透明度 —— 这就是模型的默认外观；
2. 新增 `resetPartOpacities()`，按快照恢复；
3. 在 `startMotion()` 开头调用（所有动作入口都会经过这里，包括按钮、热区、长按、待机循环）。

这样每次起新动作前先把部件恢复成“刚加载完的样子”，再让新动作自己的 `PartOpacity` 曲线接管。

### 残影修复·第二轮：变体参数复位

第一轮只复位了「部件透明度」，但实测 `ougen_8`（欧根亲王 Final Lap）仍有残留，进一步排查发现：

```
该皮肤有 idle2…idle13、touch_idle1…26 等 50 多个动作组
idle2.motion3.json：318 条曲线，其中 210 条是匿名参数（Param23 / Param158 / Param284…）
idle8.motion3.json：177 条曲线，只有 108 条与 idle2 重叠
两个动作都没有 PartOpacity 曲线
```

也就是说，这类皮肤的「换装/差分」是靠**匿名参数**驱动部件位移，而这些参数同样跨动作保留
（框架每帧 `loadParameters()` 恢复上一帧保存的值），于是 idle2 摆好的衣服在 idle8 里不会收回去。

修复（`lappmodel.ts`）：

1. `startMotion()` 里挂一个 `_pendingParameterReset` 标记；
2. 在 `update()` 的 `loadParameters()` **之后**、motion 更新之前执行 `resetVariantParameters()`；
3. 复位范围：除视线（ParamAngle*）、身体朝向、眼球、呼吸、眨眼、口型、表情相关的参数外，
   其余参数一律回默认值 —— 保留下来的这些每帧都会被重算，不会抽动。

> 顺序很关键：如果在 `startMotion()` 里直接改参数，下一帧 `loadParameters()` 会把它覆盖掉。

### SDK 修复：PartOpacity 曲线未生效（手臂重复）

`zhala_2`（扎拉 · 泳池边的“偶遇”）打开后两条手臂同时显示。根因在 **Cubism Web SDK 5-r.3 的
`Framework/src/motion/cubismmotion.ts`**：

```ts
// 原版（错的）
parameterIndex = model.getParameterIndex(curves.at(c).id);   // 用「部件 id」去参数表里查
if (parameterIndex == -1) continue;                          // 永远 -1 → 整段跳过
model.setParameterValueByIndex(parameterIndex, value);
```

PartOpacity 曲线的 `Id` 是**部件名**（如 `PartArmLMove` / `PartArmLDefault`），不在参数表里，
`getParameterIndex` 永远返回 -1 —— 于是所有 `Target: PartOpacity` 的曲线从未被应用。
`zhala_2` 用它们切换手臂的两套部件（默认手臂 / 动作手臂），两条都不隐藏 → 同时可见。

`zhala_2` 共 181 个参数、0 个匿名参数，动作里却各有 19 条 PartOpacity 曲线；
全库 8371 个动作里有 1377 个带 PartOpacity 曲线，都受这个 bug 影响。

修复：用 `getPartIndex` 查部件，`getPartOpacityByIndex` / `setPartOpacityByIndex` 读写，
并按 `fadeWeight` 混合。

> 排查过程中我前面几轮对「残影」的复位都绕在这上面了：复位到基线/默认值只会让 arm 骨架参数
> 被拉回去，越修越糟。现在的复位只碰匿名参数 `ParamNNN`（服饰/差分开关）。

### 抽屉 / 列表操作与模型的隔离

**需求**：点列表里的空白处、抽屉背景这些非按钮区域，不能连带操作模型（不能触发触摸反应、不能拖拽模型、不能改视线）。

实现（三处）：

1. `lappdelegate.ts` 的 4 个 document 级指针监听（down / move / up / cancel）开头加：

   ```ts
   if (!(e.target instanceof HTMLCanvasElement)) return;
   ```

   原版是绑在 `document` 上的，点抽屉时坐标虽然不在模型上，仍会走 `onPointBegan/Moved/Ended`
   触发命中判定和视图平移，甚至拖出画面。

2. `skins.ts` 的视线跟随同样加画布判断，指针在 UI 上时不再让角色转视线；
   滚轮缩放本来就有这个判断。

3. 手势收尾用 `downAt` 判断而不是 `event.target`：
   在画布上按下、拖到抽屉里松手，也能正常结束长按/滑动/部位形变，不会卡住状态。

### 动作按钮排序

按钮顺序不再依赖 model3.json 里键的先后，改用固定优先级（`skins.ts` 的 `MOTION_GROUP_ORDER`）：

```
login → idle → home → main_1..3 → touch_head → touch_body → touch_special
→ touch_idle* → touch_drag* → mission → mission_complete → mail → complete → wedding → effect
```

同名的数字后缀按数值升序（`idle2` 在 `idle10` 前面），未列入的组排在最后并按字母序。

实测（`ougen_8`，55 组）：`login, idle, idle2, idle3 … idle13, home, main_1 …`
（`zhala_2` 15 组）：`login, idle, home, main_1, main_2, main_3, touch_head, touch_body, touch_special, mission, …`

### 待机语音的触发条件

只有同时满足以下条件才会说待机台词（`skins.ts`）：

| 条件 | 说明 |
|---|---|
| 距最后一次操作 ≥ **45 秒** | 鼠标点击、滚轮、按键、切皮肤、点动作、触摸都会重置计时 |
| 没有语音在播 | `audio.paused` 才继续 |
| 没有动作占用 | 点动作按钮占用 15 s（动作结束回调会提前释放）；触摸/长按触发占用 12 s |

不满足条件时**推迟 5 秒再看**，不会硬等满 22–40 秒；
满足条件则按 22–40 秒的随机间隔循环。抽屉里的「待机台词」勾选框仍可整体关闭。

> 之前是固定 22–40 秒无条件说话，容易在动作播放中途突然插一句，现在按“长时间无操作”才触发。

### 搜索规则

匹配范围（全部小写后做子串匹配）：资源名、`skinId`、角色英文名、**角色中文名**、
皮肤英文名、**皮肤中文名**。

- **单字**也能搜：「欧」5 条、「企」5 条、「大」9 条、「绫」2 条；
- 多个关键词用空格分隔，要求**全部命中**（AND）：「ougen 8」→ 1 条；
- 之前只匹配 `asset / ship / skin`（全是英文），中文搜索结果恒为 0，已修复。

> 实测：「欧根」4 条、「企业」4 条、「泳池」2 条（扎拉 / 海因里希亲王）、
> 「微醺」4 条、「毒苹果」2 条、「405」8 条（skin_id 前缀）。

## 工程化整理（P0 / P1）

### 目录约定

```
web/
├─ serve.py              静态服务 + /api/update 更新接口（入口）
├─ rebuild.ps1           构建并部署
├─ 启动网页版.bat        启动 serve.py 并打开页面
├─ sdk-patches/          **SDK 补丁归档（必须保留）**
│   ├─ README.md         补丁说明与重新应用方法
│   ├─ cubismmotion-partopacity.patch
│   └─ apply-partopacity.py  幂等重新应用脚本
├─ patches-archive/      49 个一次性改写脚本（历史留存，无需再跑）
└─ site/                 部署产物
```

### SDK 补丁（重要）

工程直接改了 `Framework/src/motion/cubismmotion.ts` 的 PartOpacity 处理。
**SDK 升级/重装后必须重新应用**，否则「手臂重复」会复发：

```powershell
python D:\Live2D\web\sdk-patches\apply-partopacity.py
```

脚本幂等，锚点不匹配会拒绝执行。

### 死代码清理

删除了不再被调用的部件透明度复位链路：`capturePartDefaults()`、`resetPartOpacities()`、
`_partDefaults`、`_baselineParts`（`lappmodel.ts` 减少约 1.3 KB 源码）。
`_baselineParams` / `captureBaseline()` 保留 —— 匿名参数复位仍在使用。

### 冒烟测试

```powershell
powershell -ExecutionPolicy Bypass -File D:\Live2D\tools\smoke-test-web.ps1
```

覆盖 32 项：SDK 补丁锚点、构建、部署、服务、9 条 HTTP 可达性、
manifest 数据一致性（271 套 / 中文名 / 语音列表 / 重复 id / 模型目录）、
前端产物标记（必需 9 个、禁止 5 个）。退出码 0 表示全绿。

### 动作交叉淡化（借鉴 Unity 版）

碧蓝航线的动作素材**全部是硬切**（实测 8371 个 motion3.json 的 `FadeInTime`/`FadeOutTime` 都是 0）。
Unity 版（Azure-Gravure）在加载时把所有动作强制改成 1 秒淡入淡出，所以过渡顺滑；网页版原先是硬跳。

现在网页版默认 **0.4 秒**交叉淡化，抽屉里有「动作淡化」开关（选择记在 `localStorage['azuregravure.motionFade']`）：

```ts
motion.setFadeInTime(0.4);
motion.setFadeOutTime(0.4);
```

设置点在 `LAppModel.startMotion()` 的 `startLoadedMotion()` 内部；切换皮肤后会用当前设置重新应用。

### 顺带修复：首次点击动作不播放

排查时发现原版 `startMotion()` 的异步分支只把动作加载进缓存，**真正启动的 `startMotionPriority()`
是同步调用的**，此时 `motion` 仍是 null —— 于是某个动作**第一次点击没反应、第二次才播**。
现在加载完成的回调里直接启动（`startLoadedMotion(motion, true)`），同步分支复用同一函数。

## 官方 ship_l2d 互动表（87 个静态校验通过的模型）

`web/_sdk/.../Demo/src/ship_l2d.ts` 会按 `skinId` 读取 `tools/ship_l2d_cn.json`，把官方逐部位互动表接到鼠标交互上。当前默认启用 87 个静态校验通过的模型（名单见 `ship_l2d.ts` 的 `ENABLED_ASSETS`）；`?shipL2D=1` 可强制给其他有配置的皮肤启用。

其中 `ougen_8` 保留早期的“圈划”交互；其余 86 个模型走 `azur_gestures.ts` 的官方 Gestures 状态机：同名 drawable 条件随机、action 数组随机、action_list、按住/拖动、idle/enable/ignore、参数平滑回退，以及当前启用数据中出现的 trigger 类型（含 type 7 listener、type 10 动画进度、type 12 扩展许可、type 15/16 模型内井字棋）。下面是 `ougen_8` 第一版的交互细节。

```
http://127.0.0.1:8080/web/site/?model=ougen_8
http://127.0.0.1:8080/web/site/?model=ougen_8&debugZones=1   ← 叠加层
```

### 已实现

- 47 条规则全部加载：41 个命名命中区（26 个 `TouchIdle*`、15 个 `TouchDrag*`） + 6 条无 drawable 的参数/视角规则。
- 命中区按**命名四边形**判定，不走 `opacity < 0.4` 过滤（官方命中片很多是透明片）；命中后 `touch_idleN` 直接播指定动作，不再用三热区兜底。
- 圈划参数开关：在命中区里**按住绕圈**切换参数，范围按配置 `range`，并 clamp 到模型实际范围。`Stock1`、`Stock2`、`ShoseOff`、`ShowStar`、`BondMouth`（Drag2）等。判定：去掉 pointerdown 起点后按轨迹质心累计角度；达到 1.4π 直接通过，或轨迹覆盖质心四个象限且累计 ≥ 1.02π 也通过（容忍事件合并丢角度）。**单击 Drag2 只提示圈划、不会切换**；直线拖拽也不会通过（官方 `circle: true` 要求圈划）。
- Drag2 出现路径：`TouchIdle1` → 保持 `touch_idle1` → `TouchIdle2` → 保持 `touch_idle2` 时在场的是 `TouchDrag1(BondEyes) / TouchDrag2(BondMouth) / TouchDrag11(ShowStar) / TouchIdle9(touch_idle3)`；其中 Drag2 是圈划参数 `BondMouth`，`touch_drag2` 动作则是 `TouchDrag7`（Drag7，路径 `TouchIdle14 → TouchDrag7`）。
- 参数监听：`listener_data.change` 到达阈值时触发动作，例如 `ButtHeart1=12 → touch_idle11`、`ButtHeart1=0 → touch_idle24`、`KissShow=7 → touch_idle12`、`KissShow=0 → touch_idle24`。
- **主行为保持 + 次级队列**：初级动作播放期间（`busy`），后续的点击动作、圈划参数切换、参数监听动作，以及通用三热区/长按/横滑触发的动作，都只进入队列并提示「已排队」；等初级动作的 `onFinished` 回调真正播完后，再用 `setTimeout(..., 0)` 启动下一条（不会调用 `stopAllMotions` 中途关闭初级）。**没有排队时初级动作不会回 idle，而是停在最终姿态**（`LAppModel._holdPose`）：例如点 `TouchIdle1` 播完 `touch_idle1` 后，最终姿态会持续显示 `TouchIdle2 / TouchIdle3 / TouchIdle10 / TouchIdle18 / TouchIdle25 / TouchDrag11`，可以继续点 `TouchIdle2 → touch_idle2`；次级触发时 `startMotion` 清掉 hold 并开始下一动作。队列上限 12 条，按 FIFO 逐条执行。如果用户用抽屉里的动作按钮强行插入其它动作，轮询检测到 `motionSerial` 变化后释放锁并丢弃队列，避免把新动作当成初级而卡死。状态见 `__agShipL2D.state()` 的 `busy / busyGroup / busyForMs / heldGroup / holding / queueLength / queue`。
- **抽屉底部「触发区」按钮**（或 `?debugZones=1`）：2D canvas 叠加层，把**当前在场**的命中区按颜色画出（蓝=点击动作、橙=按住绕圈、紫=点击参数），每个框内直接标出「标签 + 触发方式 → 目标」，如 `Idle1 / 点击→touch_idle1`、`Drag11 / 圈划→ShowStar`；左上角图例说明操作方式并显示在场/总数、保持/排队状态与最近命中。按钮再点一次关闭；未启用的皮肤点击会提示未接入官方触发表。

### 关键限制（实测）

抽取出来的 `ougen_8.moc3` 里，命中四边形是否在场**随姿态变化**：初始 idle 只有 **8 个**位于可视区；动作播完若立刻回 idle，其余命中片会收回去。现在初级动作播完保持最终姿态后，状态对应的新命中区会持续显示：

| 状态 | 在场命中区 |
|---|---|
| 初始 idle | `TouchIdle1 / TouchIdle7 / TouchIdle14 / TouchIdle20` + 圈划 `TouchDrag11/15/16/17`（8 个） |
| 点 `TouchIdle1` 播完 `touch_idle1` 并保持 | `TouchIdle2 / TouchIdle3 / TouchIdle10 / TouchIdle18 / TouchIdle25` + 圈划 `TouchDrag11`（6 个） |
| 再点 `TouchIdle2` | 命中 `TouchIdle2 → touch_idle2`，进入下一状态 |

其余命中片在初始 idle 下 `opacity=0`、顶点停在画外，但会随状态切换重新出现，并不是永远不可点；目前只验证了上述状态链，未逐一验证 33 个的完整可达路径。调试 API `__agShipL2D.trigger('<TouchIdleN>')` 可直接派发全部 41 条规则验证逻辑。

其他限制：语音仍按 `<动作>.ogg` 映射，26 个 `touch_idle*` 没有同名语音文件；`circle` 的 `target`、`listener_data` 的 type 等字段语义未完全还原；圈划阈值是经验值。

### 状态链自动验证（深度 3）

`logs/s2d-bfs.js` 用无头 Edge 从初始 idle 开始做广度优先探索：每个状态都从全新页面重放路径，点击该状态所有在场 action 命中区，等待 `heldGroup === 目标动作 && !busy` 后记录结果。

- 共 **27 个保持状态**（深度 0：1、深度 1：4、深度 2：11、深度 3：11），**46 条点击转移**。
- 深度 1：4/4 成功；深度 2：11/11 成功；**深度 3：31/31 成功，0 失败**。
- 深度 3 触发 19 个不同动作（含回到已有状态的循环），新增 11 个保持状态：`touch_idle3 / 5 / 11 / 12 / 13 / 16 / 19 / 22 / 23 / 24 / 26`。
- 最大等待 12.5 秒（`touch_idle11` 的时长）；没有命中失败、没有超时。
- 证据：`logs/s2d-bfs-result.json`（完整节点/边/在场命中区/日志）。

### 调试 API

`window.__agShipL2D`：`state()`、`rules()`、`quads()`（含 `onScreen`）、`findPoint(drawable)`、`hitTestPoint(x,y)`、`trigger(drawable)`、`setParameter(name,value)`、`getParameter(name)`、`logs()`。自动验证脚本在 `logs/s2d-e2e3.js`。
