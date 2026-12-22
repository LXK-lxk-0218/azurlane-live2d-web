# 碧蓝航线语音获取工具（Azure-Gravure / AzurLaneLive2D 配套）

目标：给 `AzurLaneLive2D\Live2D\<皮肤>\<皮肤>.model3.json` 配一份 `<皮肤>/` 语音目录，
放进 `..\Voices\<皮肤>\`（或按动作名命名的 `..\VoicesByAction\<皮肤>\`），
在 Azure-Gravure 的 **Voice Directory** 填这个路径即可。

## 数据来源

[HuggingFace: Moear/AzurLane-Voice-20261118](https://huggingface.co/datasets/Moear/AzurLane-Voice-20261118)

- 9 个镜像分片 `data/archive-*.tar`（约 4.4 GB），成员路径形如 `10000/100000/battle.ogg`，
  **文件名就是游戏语音键**（detail / login / main1 / touch / touch2 …）。
- `index.sqlite3`（155 MB）：`archive_members` 给出每个音轨在分片里的 `member_offset`，
  `audio_files` 给出 `byte_size`，因此可以用 HTTP Range 只抓需要的几百 KB。
- 同一语音键通常有两条 take：镜像 Ogg（`codec='vorbis'`）和日服 CDN 重解码 FLAC（`*_1.flac`）。
  默认只取 vorbis，因为查看器只认 ogg/mp3/wav（`WebRequestHelper.GetAudioType`）。
  只有 FLAC 的皮肤用 `--to-wav` 转 16-bit WAV。

## 脚本

| 文件 | 作用 |
|---|---|
| `build_skin_map.py` | 优先用作者资源表 `skinsheet.csv`（AzurLaneLive2D README 的 Google 表格），回退到官方 `ship_skin_template`（EN/CN/JP/KR/TW），生成 `..\AzurLaneLive2D-皮肤对照.csv` |
| `fetch_voice.py <skin_id> <目录> [--to-wav]` | 按 skin_id 抓该皮肤全套语音（Range 请求，写 `<语音键>.ogg`）；`--to-wav` 用于只有 FLAC 的皮肤 |
| `fetch_many.py [并发数]` | 按对照表批量抓，已存在的自动跳过，可中断重跑 |
| `verify_voices.py [--fix]` | 与索引逐条比对（键名 + 精确字节数），`--fix` 补缺口 |
| `rename_by_action.py [--copy]` | 生成 `..\VoicesByAction\`：语音键改成动作名，默认硬链接不占额外空间 |

```powershell
cd D:\Live2D\voice-tools
python build_skin_map.py                 # 生成/刷新对照表
python fetch_voice.py 405011 ..\Voices\bisimai_2
python fetch_many.py 6                   # 全量
python verify_voices.py                  # 校验
python rename_by_action.py               # 生成按动作名命名的副本
```

## 语音键 → 动作名

查看器动作：`idle / login / effect / touch_body / touch_head / touch_special /
main_1..3 / home / mail / mission / mission_complete / complete / wedding`；
游戏语音键：`login / main1..3 / touch / headtouch / touch2 …`。映射规则：

| 游戏语音键 | 动作名 |
|---|---|
| login | login |
| touch（Touch.cs 里 `touch_body` 对应的键） | touch_body |
| headtouch | touch_head |
| touch2 | touch_special |
| main1 / main2 / main3 | main_1 / main_2 / main_3 |
| home / mail / mission / mission_complete | 同名 |
| propose | wedding |

没有动作对应的键（detail / unlock / feeling* / battle / win_mvp / lose / main4+ / expedition …）
保留原名，一个都不丢。

## 注意

- 需联网访问 huggingface.co；国内网络可能需要代理。
- `index.sqlite3`、`skinsheet.csv`、`ship_skin_template*.json` 保留在本目录即可，勿删。
- 271 个皮肤已全部映射成功（作者表格覆盖全量）。
- `--to-wav` 需要 `pip install soundfile`（自带 libsndfile）。
- 素材版权归上海蛮啾 / 厦门勇仕 / 悠星等权利人，仅供本地研究，勿分发或商用。
