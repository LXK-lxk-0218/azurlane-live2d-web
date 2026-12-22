"""Patch Azur.unity defaults so the viewer opens pre-filled with one skin.

Sets, inside the MainControl block:
  m_ShipDataPath / m_SkinDataPath / m_VoiceDataPath -> D:/Live2D/data/*.json
and inside the two TMP_InputField blocks (+ their TMP_Text children):
  the model3.json path and the action-named voice directory.

Paths use forward slashes so the Unity YAML needs no escaping.

Usage: python patch_scene.py [asset] [--dry-run]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCENE = os.path.join(ROOT, "Azure-Gravure", "Assets", "Scenes", "Azur.unity")

MODEL_FIELD = "1572634007"   # m_ModelJsonField (TMP_InputField)
VOICE_FIELD = "635327237"    # m_VoiceDirectoryField
MODEL_TEXT = "1222140406"    # TMP_Text children
VOICE_TEXT = "1124544677"

BLOCK_RE = re.compile(r"^--- !u!\d+ &(\d+)")


def yaml_str(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def split_blocks(lines):
    """Return [(fileID, start, end)] where end is exclusive."""
    marks = [(i, m.group(1)) for i, l in enumerate(lines) if (m := BLOCK_RE.match(l))]
    out = []
    for n, (i, fid) in enumerate(marks):
        end = marks[n + 1][0] if n + 1 < len(marks) else len(lines)
        out.append((fid, i, end))
    return out


def set_key(lines, start, end, key, value):
    for i in range(start, end):
        if re.match(rf"^\s+{key}:", lines[i]):
            lines[i] = f"  {key}: {value}\n"
            return True
    return False


def main():
    asset = "bisimai_2"
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args:
        asset = args[0]
    dry = "--dry-run" in sys.argv

    model_path = f"{ROOT}/{asset}".replace("\\", "/")
    model_json = f"D:/Live2D/AzurLaneLive2D/Live2D/{asset}/{asset}.model3.json"
    voice_dir = f"D:/Live2D/VoicesByAction/{asset}"
    data_dir = "D:/Live2D/data"

    with open(SCENE, encoding="utf-8") as f:
        lines = f.readlines()

    changed = []
    for fid, start, end in split_blocks(lines):
        if fid == MODEL_FIELD:
            if set_key(lines, start, end, "m_Text", yaml_str(model_json)):
                changed.append(f"input:{fid} m_Text")
            if set_key(lines, start, end, "m_TextComponent", "{fileID: %s}" % MODEL_TEXT):
                pass
        elif fid == VOICE_FIELD:
            if set_key(lines, start, end, "m_Text", yaml_str(voice_dir)):
                changed.append(f"input:{fid} m_Text")
        elif fid == MODEL_TEXT:
            if set_key(lines, start, end, "m_text", yaml_str(model_json)):
                changed.append(f"text:{fid} m_text")
        elif fid == VOICE_TEXT:
            if set_key(lines, start, end, "m_text", yaml_str(voice_dir)):
                changed.append(f"text:{fid} m_text")
        # MainControl block: found by the presence of m_ShipDataPath
        else:
            for key, fname in (
                ("m_ShipDataPath", "ship_list.json"),
                ("m_SkinDataPath", "ship_skin_list.json"),
                ("m_VoiceDataPath", "voiceline.json"),
            ):
                if any(re.match(rf"^\s+{key}:", l) for l in lines[start:end]):
                    if set_key(lines, start, end, key, yaml_str(f"{data_dir}/{fname}")):
                        changed.append(f"main:{fid} {key}")

    print("changes:", ", ".join(changed) if changed else "none")
    if dry:
        return 0

    with open(SCENE, "w", encoding="utf-8", newline="") as f:
        f.writelines(lines)
    print(f"wrote {SCENE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
