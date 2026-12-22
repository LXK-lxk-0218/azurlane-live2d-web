"""把从游戏里提取出来的 Live2D 模型导入工程。

用法：
    python tools/import_l2d.py <导出根目录> [--copy] [--dry-run]

导出根目录里通常长这样（AssetStudio / UnityLive2DExtractor 的输出）：

    导出根目录/xianghe_3/xianghe_3.model3.json
    导出根目录/xianghe_3/xianghe_3.moc3
    导出根目录/xianghe_3/textures/texture_00.png
    导出根目录/xianghe_3/motions/idle.motion3.json

脚本会：
  1. 找出所有包含 <名字>/<名字>.model3.json 的目录；
  2. 校验 model3.json 引用的 moc3 / 贴图 / 动作 / 物理是否齐全；
  3. 复制（默认）到 D:\\Live2D\\AzurLaneLive2D\\Live2D\\<名字>\\，已存在则跳过（加 --overwrite 覆盖）；
  4. 打印后续需要跑的清单命令。
"""
import json
import os
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D"
DEST_ROOT = os.path.join(ROOT, "AzurLaneLive2D", "Live2D")


def validate(model_dir: str, name: str):
    """返回 (是否完整, 问题列表)。"""
    problems = []
    model_json = os.path.join(model_dir, f"{name}.model3.json")
    try:
        with open(model_json, encoding="utf-8") as f:
            spec = json.load(f)
    except Exception as exc:  # noqa: BLE001
        return False, [f"model3.json 解析失败: {exc}"]

    refs = spec.get("FileReferences") or {}

    def need(rel, label):
        if not rel:
            return
        if not os.path.isfile(os.path.join(model_dir, rel)):
            problems.append(f"{label} 缺失: {rel}")

    need(refs.get("Moc"), "moc3")
    for tex in refs.get("Textures") or []:
        need(tex, "贴图")
    need(refs.get("Physics"), "物理")
    need(refs.get("Pose"), "Pose")
    for group, items in (refs.get("Motions") or {}).items():
        for item in items:
            need(item.get("File"), f"动作({group})")

    if not refs.get("Moc"):
        problems.append("model3.json 里没有 Moc 字段")

    return len(problems) == 0, problems


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    src_root = os.path.abspath(sys.argv[1])
    if not os.path.isdir(src_root):
        print(f"目录不存在: {src_root}")
        return 1

    use_copy = "--copy" in sys.argv or True  # 默认复制，保留原提取目录
    dry_run = "--dry-run" in sys.argv
    overwrite = "--overwrite" in sys.argv

    found = []
    for dirpath, _dirs, files in os.walk(src_root):
        name = os.path.basename(dirpath)
        model_json = f"{name}.model3.json"
        if model_json in files:
            found.append((dirpath, name))

    if not found:
        print("没找到任何 <名字>/<名字>.model3.json")
        return 1

    ok_count = skip_count = bad_count = 0
    for src_dir, name in sorted(found):
        dest_dir = os.path.join(DEST_ROOT, name)
        if os.path.isdir(dest_dir) and not overwrite:
            print(f"[跳过] {name}（已存在）")
            skip_count += 1
            continue

        good, problems = validate(src_dir, name)
        if not good:
            print(f"[问题] {name}")
            for p in problems[:5]:
                print("        ", p)
            bad_count += 1
            continue

        if dry_run:
            print(f"[dry] {name} -> {dest_dir}")
            ok_count += 1
            continue

        if os.path.isdir(dest_dir):
            shutil.rmtree(dest_dir)
        shutil.copytree(src_dir, dest_dir)
        print(f"[导入] {name} -> {dest_dir}")
        ok_count += 1

    print(f"\n完成：导入 {ok_count}，跳过 {skip_count}，有问题 {bad_count}")
    if ok_count and not dry_run:
        print("\n接下来重建清单与网页：")
        print("  python voice-tools\\build_skin_map.py")
        print("  python voice-tools\\build_manifest.py")
        print("  python tools\\build_voice_texts.py")
        print("  python tools\\build_zh_names.py")
        print("  powershell -File D:\\Live2D\\web\\rebuild.ps1")
    return 0 if bad_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
