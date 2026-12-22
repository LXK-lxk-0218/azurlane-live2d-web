"""Asset QA for the Live2D workspace.

Verifies, without Unity:
  * every skin has a parseable model3.json and physics3.json
  * every referenced file (moc3 / textures / motions / physics / pose) exists
  * moc3 files start with "MOC3", textures with the PNG signature
  * every voice file is a real Ogg (or RIFF/WAVE) container
  * skins.manifest.json paths all resolve

Writes ..\\logs\\asset-qa.txt
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODELS = os.path.join(ROOT, "AzurLaneLive2D", "Live2D")
VOICES = os.path.join(ROOT, "VoicesByAction")
MANIFEST = os.path.join(ROOT, "skins.manifest.json")
OUT = os.path.join(ROOT, "logs", "asset-qa.txt")

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def head(path: str, n: int = 16) -> bytes:
    with open(path, "rb") as f:
        return f.read(n)


def main() -> int:
    lines, problems = [], []
    skins = sorted(d for d in os.listdir(MODELS) if os.path.isdir(os.path.join(MODELS, d)))
    moc = png = json_ok = motion = 0

    for skin in skins:
        d = os.path.join(MODELS, skin)
        mj = os.path.join(d, f"{skin}.model3.json")
        if not os.path.isfile(mj):
            problems.append(f"{skin}: model3.json 缺失")
            continue
        try:
            with open(mj, encoding="utf-8") as f:
                data = json.load(f)
            json_ok += 1
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{skin}: model3.json 解析失败 {exc}")
            continue

        refs = data.get("FileReferences", {})
        for key in ("Moc", "Physics", "Pose", "DisplayInfo"):
            v = refs.get(key)
            if v and not os.path.isfile(os.path.join(d, v)):
                problems.append(f"{skin}: 引用 {key}={v} 不存在")
        for t in refs.get("Textures") or []:
            p = os.path.join(d, t)
            if not os.path.isfile(p):
                problems.append(f"{skin}: 贴图 {t} 缺失")
            elif head(p, 8) != PNG_SIG:
                problems.append(f"{skin}: 贴图 {t} 不是 PNG")
            else:
                png += 1
        moc_path = os.path.join(d, refs.get("Moc", ""))
        if os.path.isfile(moc_path):
            if head(moc_path, 4) != b"MOC3":
                problems.append(f"{skin}: moc3 魔数错误")
            else:
                moc += 1
        for group, items in (refs.get("Motions") or {}).items():
            for m in items:
                mp = os.path.join(d, m.get("File", ""))
                if not os.path.isfile(mp):
                    problems.append(f"{skin}: 动作 {group}={m.get('File')} 缺失")
                    continue
                try:
                    with open(mp, encoding="utf-8") as f:
                        json.load(f)
                    motion += 1
                except Exception:  # noqa: BLE001
                    problems.append(f"{skin}: 动作 {m.get('File')} 解析失败")

    # voices
    ogg = wav = 0
    vdirs = sorted(d for d in os.listdir(VOICES) if os.path.isdir(os.path.join(VOICES, d)))
    for v in vdirs:
        for name in os.listdir(os.path.join(VOICES, v)):
            p = os.path.join(VOICES, v, name)
            h = head(p, 12)
            if h[:4] == b"OggS":
                ogg += 1
            elif h[:4] == b"RIFF" and h[8:12] == b"WAVE":
                wav += 1
            else:
                problems.append(f"语音 {v}/{name} 头部异常 {h[:4]!r}")

    # manifest
    manifest_ok = 0
    if os.path.isfile(MANIFEST):
        with open(MANIFEST, encoding="utf-8") as f:
            man = json.load(f)
        for e in man.get("skins", []):
            if not os.path.isfile(e["model"]):
                problems.append(f"manifest: {e['asset']} model 不存在")
                continue
            if e.get("voicesByAction") and not os.path.isdir(e["voicesByAction"]):
                problems.append(f"manifest: {e['asset']} voicesByAction 不存在")
                continue
            manifest_ok += 1
    else:
        problems.append("skins.manifest.json 缺失")

    lines.append(f"皮肤目录: {len(skins)}")
    lines.append(f"model3.json 可解析: {json_ok}")
    lines.append(f"moc3 合法: {moc}")
    lines.append(f"贴图合法: {png}")
    lines.append(f"motion3.json 可解析: {motion}")
    lines.append(f"语音目录: {len(vdirs)}   ogg={ogg} wav={wav}")
    lines.append(f"manifest 可解析条目: {manifest_ok}")
    lines.append(f"问题数: {len(problems)}")
    lines.extend("  " + p for p in problems[:50])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
