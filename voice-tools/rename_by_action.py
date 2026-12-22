"""Mirror Voices/ into VoicesByAction/ with voice keys renamed to motion names.

The viewer plays motions named idle / login / effect / touch_body / touch_head /
touch_special / main_1..3 / home / mail / mission / mission_complete / ... while
the game's voice keys are login / main1..3 / touch / headtouch / touch2 / ...
This makes a second tree where the file names line up with the motion names
(see Touch.cs: touch -> touch_body, headtouch -> touch_head, touch2 -> touch_special).

Files are hard-linked, so the second tree costs no extra disk space on NTFS.
Keys without a motion counterpart keep their original name, so nothing is lost.

Usage:  python rename_by_action.py [--copy]
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "Voices")
DST = os.path.join(ROOT, "VoicesByAction")

# game voice key -> motion name in *.model3.json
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


def main():
    use_copy = "--copy" in sys.argv
    os.makedirs(DST, exist_ok=True)
    moved = kept = linked = copied = 0
    collisions, per_folder = [], []

    for skin in sorted(os.listdir(SRC)):
        src_dir = os.path.join(SRC, skin)
        if not os.path.isdir(src_dir):
            continue
        dst_dir = os.path.join(DST, skin)
        os.makedirs(dst_dir, exist_ok=True)
        seen = {}
        n = 0
        for name in sorted(os.listdir(src_dir)):
            stem, ext = os.path.splitext(name)
            if ext.lower() not in (".ogg", ".wav", ".mp3"):
                continue
            key = stem
            target = f"{MOTION_MAP.get(key, key)}{ext.lower()}"
            if target in seen:
                collisions.append(f"{skin}/{target} <- {seen[target]} & {key}")
                target = f"{key}{ext.lower()}"  # keep the second one under its own name
            seen[target] = key
            out = os.path.join(dst_dir, target)
            if os.path.exists(out):
                continue
            if use_copy:
                shutil.copy2(os.path.join(src_dir, name), out)
                copied += 1
            else:
                try:
                    os.link(os.path.join(src_dir, name), out)
                    linked += 1
                except OSError:
                    shutil.copy2(os.path.join(src_dir, name), out)
                    copied += 1
            if key in MOTION_MAP:
                moved += 1
            else:
                kept += 1
            n += 1
        per_folder.append(n)

    print(f"folders: {len(per_folder)}  renamed: {moved}  kept original: {kept}")
    print(f"hard-linked: {linked}  copied: {copied}")
    if collisions:
        print("collisions:", collisions[:5])
    print("mapping used:", MOTION_MAP)


if __name__ == "__main__":
    main()
