"""README：记录 P0/P1 的工程化改动与冒烟测试。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")

PATH = r"D:\Live2D\web\README.md"
SECTION = """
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
python D:\\Live2D\\web\\sdk-patches\\apply-partopacity.py
```

脚本幂等，锚点不匹配会拒绝执行。

### 死代码清理

删除了不再被调用的部件透明度复位链路：`capturePartDefaults()`、`resetPartOpacities()`、
`_partDefaults`、`_baselineParts`（`lappmodel.ts` 减少约 1.3 KB 源码）。
`_baselineParams` / `captureBaseline()` 保留 —— 匿名参数复位仍在使用。

### 冒烟测试

```powershell
powershell -ExecutionPolicy Bypass -File D:\\Live2D\\tools\\smoke-test-web.ps1
```

覆盖 32 项：SDK 补丁锚点、构建、部署、服务、9 条 HTTP 可达性、
manifest 数据一致性（271 套 / 中文名 / 语音列表 / 重复 id / 模型目录）、
前端产物标记（必需 9 个、禁止 5 个）。退出码 0 表示全绿。
"""
with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
if "## 工程化整理（P0 / P1）" in text:
    print("已存在")
else:
    with io.open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text.rstrip() + "\n" + SECTION)
    print("已追加")
