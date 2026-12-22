"""文档补充：一键更新按钮。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

WEB = r"D:\Live2D\web\README.md"
UPD = r"D:\Live2D\更新资源.md"

WEB_SECTION = """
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
"""

UPD_SECTION = """
---

## 六、一键更新（推荐）

网页抽屉底部点 **更新素材**，等同于按顺序跑下面这些步骤（服务端是 `web/serve.py`）：

```powershell
git -C D:\\Live2D\\AzurLaneLive2D pull --ff-only
git -C D:\\Live2D\\AzurLaneLive2D lfs pull --include="Live2D/*/*.moc3,Live2D/*/textures/*.png"
python voice-tools\\build_skin_map.py
python voice-tools\\fetch_many.py 6
python voice-tools\\verify_voices.py --fix
python voice-tools\\rename_by_action.py
python voice-tools\\build_manifest.py
python tools\\build_voice_texts.py
python tools\\build_zh_names.py
powershell -File D:\\Live2D\\web\\rebuild.ps1
```

更新完会自动切换到中文名并刷新皮肤列表。

离线/不想动 git 时，直接调接口：

```powershell
curl.exe -X POST "http://127.0.0.1:8080/api/update?offline=1"
curl.exe "http://127.0.0.1:8080/api/update/status"
```
"""

for path, section, marker in (
    (WEB, WEB_SECTION, "### 一键更新（抽屉里的「更新素材」）"),
    (UPD, UPD_SECTION, "## 六、一键更新（推荐）"),
):
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if marker in text:
        print(f"{path}: 已存在")
        continue
    text = text.rstrip() + "\n" + section
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"{path}: 已追加")
