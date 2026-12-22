"""把 BlhxCueDecoder 解出来的游戏语音导入 VoicesByAction。

用法：
    python tools/import_cue.py <解码输出目录> [--copy] [--overwrite] [--dry-run]

目录约定：解码结果通常是  <任意层级>/<skin_id>/<game_key>.ogg
   例： cue_out/100000/login.ogg      → VoicesByAction/<资源名>/login.ogg
         cue_out/405011/headtouch.ogg  → VoicesByAction/bisimai_2/touch_head.ogg

skin_id → 资源名的对照来自 skins.manifest.json；
game_key → 动作名 的映射与 voice-tools/rename_by_action.py 一致。
默认只补齐缺失文件；加了 --overwrite 才会覆盖已有文件。
"""
import json
import os
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D"
MANIFEST = os.path.join(ROOT, "skins.manifest.json")
DST_ROOT = os.path.join(ROOT, "VoicesByAction")
AUDIO_EXT = (".ogg", ".wav", ".mp3", ".opus", ".m4a")

MOTION_MAP = {
    "login": "login",
    "touch": "touch_body",
    "headtouch": "touch_head",
    "touch2": "touch_special",
    "main1": "main_1",
    "main2": "main_2",
    "main3": "main_3",
    "home": "home",
    "mail": "mail",
    "mission": "mission",
    "mission_complete": "mission_complete",
    "propose": "wedding",
}


def load_skin_map():
    with open(MANIFEST, encoding="utf-8") as f:
        data = json.load(f)
    mapping = {}
    for entry in data["skins"]:
        sid = str(entry.get("skinId") or "")
        asset = entry.get("asset") or ""
        if not sid or not asset:
            continue
        # 同一 skin_id 有和谐版（_hx）时优先用原版
        current = mapping.get(sid)
        if current is None or (current.endswith("_hx") and not asset.endswith("_hx")):
            mapping[sid] = asset
    return mapping


def find_skin_id(parts, skin_map):
    for part in reversed(parts):
        if part in skin_map:
            return part
    return None


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    src_root = os.path.abspath(sys.argv[1])
    if not os.path.isdir(src_root):
        print(f"目录不存在: {src_root}")
        return 1

    use_copy = "--copy" in sys.argv
    overwrite = "--overwrite" in sys.argv
    dry_run = "--dry-run" in sys.argv

    skin_map = load_skin_map()
    linked = copied = skipped = unknown = 0
    unknown_samples = []

    for dirpath, _dirs, files in os.walk(src_root):
        for name in files:
            stem, ext = os.path.splitext(name)
            if ext.lower() not in AUDIO_EXT:
                continue

            rel_parts = os.path.relpath(dirpath, src_root).replace("\\", "/").split("/")
            skin_id = find_skin_id(rel_parts + [stem], skin_map)
            if skin_id is None:
                unknown += 1
                if len(unknown_samples) < 10:
                    unknown_samples.append(os.path.join(dirpath, name))
                continue

            asset = skin_map[skin_id]
            target_name = f"{MOTION_MAP.get(stem.lower(), stem)}{ext.lower()}"
            target_dir = os.path.join(DST_ROOT, asset)
            target = os.path.join(target_dir, target_name)

            if os.path.exists(target) and not overwrite:
                skipped += 1
                continue

            if dry_run:
                print(f"[dry] {os.path.join(asset, target_name)}  <=  {os.path.relpath(os.path.join(dirpath, name), src_root)}")
                copied += 1
                continue

            os.makedirs(target_dir, exist_ok=True)
            src_file = os.path.join(dirpath, name)
            if os.path.exists(target):
                os.remove(target)
            if use_copy:
                shutil.copy2(src_file, target)
                copied += 1
            else:
                try:
                    os.link(src_file, target)  # 同盘硬链接，不占空间
                    linked += 1
                except OSError:
                    shutil.copy2(src_file, target)
                    copied += 1

    print(f"完成：链接 {linked}，复制 {copied}，跳过（已存在）{skipped}，无法识别皮肤 {unknown}")
    if unknown_samples:
        print("无法识别的样例（目录里没有 6 位 skin_id）:")
        for sample in unknown_samples:
            print("  ", sample)
    print("\n接下来重建：")
    print("  python voice-tools\\build_manifest.py")
    print("  python tools\\build_voice_texts.py")
    print("  python tools\\build_zh_names.py")
    print("  powershell -File D:\\Live2D\\web\\rebuild.ps1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
