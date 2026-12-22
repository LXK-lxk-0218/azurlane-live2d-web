# Azure Gravure Web

> 在浏览器里浏览碧蓝航线（Azur Lane）的 Live2D 皮肤。
> 271 套模型 · 3328 条语音 · 3323 条中日台词 · 中英双语搜索 · 素材一键更新

纯前端实现（TypeScript + Vite + Live2D Cubism SDK for Web），
起一个本地静态服务即可使用，无需 Unity、无需安装客户端。

![license](https://img.shields.io/badge/license-MIT-blue)
![sdk](https://img.shields.io/badge/Cubism%20SDK-5--r.3-orange)
![skins](https://img.shields.io/badge/skins-271-green)

---

## 功能

| 分类 | 能力 |
|---|---|
| **浏览** | 左侧抽屉列表，271 套皮肤；中文名 / 英文名 / `skin_id` / 资源名搜索，空格分隔多关键词 |
| **动作** | 按 `login → idle → home → main_* → touch_*` 固定顺序排列；0.4 秒交叉淡化（可关） |
| **热区** | 头 / 胸 / 身三个标准热区精确命中；任意部位点击按高度分区兜底 |
| **语音** | 动作 ↔ 语音手动绑定、试听、解绑（存 `localStorage`）；切皮肤立刻停旧语音 |
| **台词** | 中日双语气泡，跟随语音显示，可关 |
| **手势** | 长按 0.6 秒触发特殊反应；横滑切 `main_1` / `main_2`；拖动带部位形变 |
| **视角** | 鼠标悬停视线跟随（可选仅拖拽）；移动端陀螺仪跟随；滚轮缩放 0.6–3.5×；双击全屏 |
| **待机** | 静默 45 秒且无动作播放时，才随机说一句待机台词 |
| **视觉** | 径向渐变背景、换装闪白转场、合成表情（默认 / 笑颜 / 惊讶 / 害羞）、可开关 BGM |
| **运维** | 抽屉内「更新素材」一键跑完整流水线；`smoke-test-web.ps1` 32 项冒烟检查 |

---

## 技术栈

```
前端      TypeScript 5 + Vite 6
渲染      Live2D Cubism SDK for Web 5-r.3（WebGL）
目录索引  Python 3 脚本（标准库为主）
本地服务  serve.py（Python 标准库 http.server + 线程化更新接口）
数据      271 套 model3.json / moc3 / 贴图 / 动作 / 物理
```

架构三条线：

```
浏览器 ──▶ /skins.manifest.json ──▶ 皮肤列表、语音文件清单
        ──▶ /AzurLaneLive2D/Live2D/<资源名>/...  ──▶ Cubism 加载并渲染
        ──▶ /VoicesByAction/<资源名>/<动作名>.ogg ──▶ 语音
本地服务 serve.py 额外提供 POST /api/update，页面上的「更新素材」按钮调用它执行更新流水线
```

---

## 目录结构

```
D:\Live2D\
├─ web\
│   ├─ serve.py              静态服务 + /api/update（入口）
│   ├─ rebuild.ps1           构建并部署
│   ├─ 启动网页版.bat        启动服务并打开浏览器
│   ├─ sdk-patches\          **SDK 补丁归档（必须保留）**
│   ├─ patches-archive\      52 个一次性改写脚本（历史留存）
│   └─ site\                 部署产物
├─ tools\                    素材处理、审计、冒烟测试脚本
├─ voice-tools\              语音抓取 / 校验 / 改名 / 清单生成
├─ AzurLaneLive2D\Live2D\    271 套模型（不进仓库）
├─ VoicesByAction\           语音，文件名 = 动作名（不进仓库）
├─ skins.manifest.json       皮肤与语音索引
└─ 下载与使用.md             **完整安装与使用文档**
```

---

## 快速开始

仓库**自带构建产物**（`web/site`），所以运行只需要「素材 + Python」，不需要 Node 和 SDK。

```powershell
# 1. 克隆
git clone https://github.com/LXK-lxk-0218/azurlane-live2d-web.git D:\Live2D

# 2. 一键下载素材（模型 + 语音，约 7~8 GB）
双击 下载素材.bat
#    只想先试几套：
#    powershell -ExecutionPolicy Bypass -File setup-assets.ps1 -Sample 3

# 3. 启动
双击 web\启动网页版.bat
# 浏览器访问 http://127.0.0.1:8080/web/site/
```

`下载素材.bat` 会自动：检查 git / git-lfs / Python → 克隆模型仓库 → 拉取模型实体（LFS）→ 下载语音索引 → 抓取并整理语音。已存在的文件会跳过，可反复执行、可中断续传。

需要 git-lfs：`winget install --id GitHub.GitLFS`。

改代码时才需要 Node + SDK：

```powershell
# 安装 SDK 到 web\_sdk\，应用补丁，然后构建
python web\sdk-patches\apply-partopacity.py
powershell -File web\rebuild.ps1
```

> **必须走 HTTP**：直接双击 `index.html`（`file://`）会因跨域读不到模型。
> **必须用 `serve.py` 启动**：`python -m http.server` 没有更新接口，页面上的「更新素材」按钮会不可用。

详细步骤、目录约定、故障排查见 **[下载与使用.md](下载与使用.md)**。

---

## SDK 补丁（重要）

工程直接修改了 Cubism SDK 的一处源码，**SDK 升级或重装后必须重新应用**，否则「手臂重复」问题会复现。

```powershell
python D:\Live2D\web\sdk-patches\apply-partopacity.py
```

问题根源：`Framework/src/motion/cubismmotion.ts` 在处理 `PartOpacity` 曲线时，用 `getParameterIndex`
去查「部件名」，永远返回 `-1`，导致全库 **1377 / 8371** 个动作的部件透明度曲线从未生效。

---

## 致谢

这个项目能跑起来，靠的是下面这些人和项目的工作。

**素材与数据**

- [bungaku-moe/AzurLaneLive2D](https://github.com/bungaku-moe/AzurLaneLive2D) — 271 套 Live2D 模型（moc3 / 贴图 / 动作 / 物理），没有它就没有画面；
- [Moear · AzurLane-Voice](https://huggingface.co/datasets/Moear/AzurLane-Voice-20261118) — 3328 条语音索引与音频分片；
- [AzurLaneTools/AzurLaneData](https://github.com/AzurLaneTools/AzurLaneData) — 官方配置表（`ship_skin_template` 五服、船组与角色名），中文名与皮肤 id 校正全靠它。

**工程与思路**

- [bungaku-moe/Azure-Gravure](https://github.com/bungaku-moe/Azure-Gravure) — 同名的 Unity 桌面查看器。热区约定（TouchHead / TouchBody / TouchSpecial）、动作分层、交叉淡化的做法都参考了它，本次还从它的源码里定位到了 SDK 的 PartOpacity 缺陷；
- [clam314/bd2web](https://github.com/clam314/bd2web) — 「静态站点 + 官方播放器 + 数据表」的整体架构参考；
- [Live2D Cubism SDK for Web](https://www.live2d.com/en/sdk/download/web/) — 渲染与动作播放的基础，以及自带的 Demo 工程骨架。

**工具**

- Vite、TypeScript、Node.js —— 前端构建；
- Python 标准库（`http.server`）—— 本地服务与更新接口；
- [AssetStudio](https://github.com/Perfare/AssetStudio) / [UnityLive2DExtractor](https://github.com/Perfare/UnityLive2DExtractor) —— 文档中「从游戏本体提取」一节使用的工具。

**原作**

- 上海蛮啾网络、厦门勇仕网络、悠星网络 —— 碧蓝航线及其全部美术、语音与文本。本项目的所有素材版权都归他们，代码只是把这些素材放进浏览器里查看。

## 素材与版权

- 本项目**不包含任何游戏素材**（模型 / 语音 / 台词）；
- 素材版权归上海蛮啾 / 厦门勇仕 / 悠星等权利人，请自行从合法途径获取，仅用于本地个人研究；
- Live2D Cubism SDK 遵循 Live2D 官方许可：个人 / 小规模免费，商用需另行授权；
- 若你是权利人并认为本项目有不妥，请提 issue，会立即处理。

## 免责声明

**1. 非官方项目**

本项目是个人出于技术兴趣编写的查看器，与上海蛮啾网络科技有限公司、厦门勇仕网络技术股份有限公司、
悠星网络科技有限公司（Yostar）、Live2D Inc.（株式会社 Live2D）**均无隶属、合作或授权关系**，
不代表上述任何一方的立场，也未获得其背书。

**2. 不含素材**

本仓库仅包含**源代码、文档与元数据索引**。任何模型文件（`.moc3` / `.model3.json` / 贴图 / 动作 / 物理）、
语音文件、台词文本**均不在本仓库内**，需要使用者自行准备。README 与《下载与使用.md》中提到的第三方链接，
仅为技术说明，本项目不对其内容、合法性或可用性负责。

**3. 使用责任**

使用者应确保其获取、使用素材的行为符合所在地区的法律法规以及相关权利人的授权条款。
**因使用、修改、分发本项目或其所依赖素材而产生的任何直接或间接后果，由使用者自行承担**，
项目作者不承担任何责任。

**4. 禁止商业使用**

本项目及其文档仅用于**学习、研究与个人非商业用途**。如需商用（包括但不限于二次分销、
嵌入商业产品、用于付费服务），请自行取得 Live2D 官方授权及素材权利人的许可。

**5. 权利通知**

若任何权利人认为本仓库中的代码、文档或元数据索引侵犯其权益，请通过 GitHub Issue 联系，
核实后将**立即删除相关内容或调整实现方式**。

**6. 无担保**

本项目按「现状」提供，不附带任何明示或默示的担保，包括但不限于可用性、正确性与特定用途适用性。
使用前请自行评估风险。

**7. 第三方组件**

项目使用 Live2D Cubism SDK for Web，其使用须遵守 [Live2D 软件许可协议](https://www.live2d.com/eula/live2d-proprietary-software-license-agreement_cn.html)；
构建依赖 Vite、TypeScript 等开源组件，各自遵循其原有许可。

## 许可

代码部分以 MIT 许可发布；第三方 SDK 与素材沿用各自许可。

## 相关项目

- [bungaku-moe/Azure-Gravure](https://github.com/bungaku-moe/Azure-Gravure) — 同名的 Unity 桌面版查看器，动作分层的思路来源于此
- [bungaku-moe/AzurLaneLive2D](https://github.com/bungaku-moe/AzurLaneLive2D) — 模型资源仓库
- [clam314/bd2web](https://github.com/clam314/bd2web) — 「静态站点 + 官方播放器」思路参考
