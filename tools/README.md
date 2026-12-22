# Live2D 工具集（Azure-Gravure 配套）

> ⚠️ **2026-12-22**：Unity 编辑器与 `Azure-Gravure` 工程已删除，当前只用网页版
> （`D:\Live2D\web`）。下表中带 🕰 的条目只在**恢复 Unity 版**时才会用到，已归档保留。

全部路径以 `D:\Live2D` 为准。

## voice-tools/ —— 语音抓取与校验

| 脚本 | 作用 |
|---|---|
| `build_skin_map.py` | 生成 `..\AzurLaneLive2D-皮肤对照.csv`（作者表格优先，五服模板兜底） |
| `fetch_voice.py <skin_id> <目录> [--to-wav]` | 抓单套语音（HTTP Range 只取需要的字节）；`--to-wav` 处理只有 FLAC 的皮肤 |
| `fetch_many.py [并发]` | 批量抓取，已存在自动跳过 |
| `verify_voices.py [--fix]` | 与 `index.sqlite3` 逐条比对并补缺 |
| `rename_by_action.py [--copy]` | 生成 `..\VoicesByAction\`（语音键→动作名，硬链接不占空间） |
| `build_manifest.py` | 生成 `..\skins.manifest.json` 与 `..\皮肤切换清单.md` |
| `index.sqlite3` / `skinsheet.csv` / `ship_skin_template*.json` | 数据源，勿删 |

## tools/ —— 工程侧工具

| 脚本 | 作用 |
|---|---|
| `install-unity.ps1` | 装官方 Unity 6000.0.48f1 到 `D:\Unity\6000.0.48f1`，自动探测代理（国内 CDN 只到 6000.0.30f1，48f1 必须走代理） |
| `doctor.ps1` | 一键体检：编辑器 / license / 补丁是否生效 / URP 版本 / 数据 / 模型语音 / 清单 / 磁盘 |
| `open-project.bat` | 用已装的编辑器打开 `D:\Live2D\Azure-Gravure`（优先 48f1 → 85f2 → 30f1） |
| `set-project-version.ps1 [版本] [changeset]` | 改写 `ProjectVersion.txt`；`-Restore` 还原 git 里的原值 |
| `build_data_json.py` | 由皮肤对照表生成 `D:\Live2D\data\{ship_list,ship_skin_list,voiceline}.json` |
| `patch_scene.py [资产名]` | 把 `Azur.unity` 里的模型/语音输入框与三个数据库路径改成默认值（默认 `bisimai_2`） |
| `asset_qa.py` | 不用 Unity 校验全部资源：moc3 魔数、PNG 头、model3/motion3 可解析、ogg/wav 头、清单路径，输出 `logs\asset-qa.txt` |
| `check_package_resolution.py` | 检查 `Packages/manifest.json` 每个依赖能否满足（内置包 / git / registry 实测） |
| `check_guid_refs.py` | 检查场景/设置里引用的 GUID 是否能在项目内找到 |
| `locate_package_guids.py` | 把找不到的 GUID 到编辑器内置包里定位（判断是包资源还是真的丢了） |
| `inspect_accounts.py` | 只读检查 Unity Hub 是否有缓存登录（不打印任何密钥） |
| `compile_check.py` | 用 Roslyn 把工程源码对齐真实 Unity 程序集做类型检查（不启动 Unity） |
| `vendor_packages.py [--restore]` | 把 6 个 git 包改成 `D:\Live2D\packages` 下的本地 `file:` 路径（GitHub 不通时用），`--restore` 还原 |
| `smoke-test.ps1` | 等 license → batchmode 导入 → 生成 `logs\smoke-test.md` |
| `7za/`、`7zextra/` | 解包用的 7-Zip 命令行（安装器提权失败时的后备方案） |

### 当前已装编辑器

`D:\Unity\6000.0.30f1\Editor\Unity.exe`（`-version` 已验证输出 `6000.0.30f1`）。
安装方式：从国内 CDN 直下 NSIS 安装包，用 `__COMPAT_LAYER=RunAsInvoker` 免提权静默安装
（`/S /D=D:\Unity\6000.0.30f1`）。装完只剩 license 未激活。

### 常用命令

```powershell
cd D:\Live2D\tools
python build_data_json.py                 # 重建 data\*.json
python patch_scene.py lingbo              # 把场景默认换成绫波
python patch_scene.py bisimai_2 --dry-run # 只看会改哪些字段
```

## 工程侧两处补丁

1. `Assets/Scripts/Components/CharacterViewer.cs`：Pose 先解析路径、判空再 `LoadFrom`，
   避免 `"Pose": null` 的模型（几乎全部碧蓝航线模型）在初始化时抛空引用。
2. `Assets/Scripts/Utils/WebRequestHelper.cs`：新增 `ToRequestUrl`，把本地路径转成
   `file:///` URI；4 处 `UnityWebRequest.Get` 与 `GetAudioClip` 全部改用。

回滚：`cd D:\Live2D\Azure-Gravure; git checkout -- .`
