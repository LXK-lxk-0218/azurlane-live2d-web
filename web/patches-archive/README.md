# 一次性补丁脚本归档

这里存放的是开发过程中用于**一次性改写源码**的脚本（`patch_*.py` / `fix_*.py` 等），共 49 个。
它们已经执行过、结果已落到源码里，**不需要再运行**，保留只为追溯「某处代码是怎么改成现在这样的」。

## 使用注意

- 这些脚本都是**字符串替换式**的，锚点基于当时的源码；现在源码已经变化，绝大多数会报「锚点缺失」并拒绝执行（这是设计如此，不会破坏文件）；
- 个别脚本是「查看用」的（`_peek_pointerup.py`、`check_hitareas.py`），只打印内容；
- 唯一需要长期保留的是 **SDK 补丁**，见 `D:\Live2D\web\sdk-patches\`。

## 与当前功能相关的关键改动（按时间顺序）

| 脚本 | 改了什么 |
|---|---|
| `patch_demo.py` / `patch_motion_ui.py` / `patch_bgm.py` / `patch_bubble.py` | 抽屉布局、动作栏、语音栏、BGM、台词气泡 |
| `patch_interact.py` | 热区命中 + 语音事件 |
| `patch_expression.py` | 合成表情 |
| `patch_gyro.py` | 陀螺仪跟随 |
| `patch_partfeedback.py` | 拖动部位形变 |
| `patch_zoom.py`（含在 patch_zoom 系列） | 滚轮缩放 / 双击复位 / F 全屏 |
| `patch_transition_gesture.py` / `patch_gestures_v2.py` | 长按 / 滑动 |
| `patch_anypart.py` / `patch_anchor_zone.py` | 任意部位点击分区 |
| `patch_sync_login.py` | login 语音等模型就绪再播 |
| `patch_anim_only.py`（即 `patch_anon_only.py`） | 残影修复：只复位匿名参数 |
| `patch_partopacity_sdk.py` | **SDK PartOpacity 修复**（手臂重复根因，已单独归档） |
| `patch_search.py` | 搜索支持中文与多关键词 |
| `patch_idle_voice*.py` | 待机语音只在长时间无操作时触发 |
| `patch_motion_sort.py` | 动作按钮排序 |
| `patch_ui_click_isolation.py` | UI 区域操作不影响模型 |
