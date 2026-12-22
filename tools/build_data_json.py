"""Generate the three databases MainControl loads, from the skin map.

MainControl currently only stores these but never reads them (see
Assets/Scripts/Core/MainControl.cs), so they exist to keep the startup log clean
and to leave a hook for a future ship picker.

Output -> D:\\Live2D\\data\\{ship_list,ship_skin_list,voiceline}.json
"""
import csv
import json
import os
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV_PATH = os.path.join(ROOT, "AzurLaneLive2D-皮肤对照.csv")
OUT_DIR = os.path.join(ROOT, "data")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    ships = OrderedDict()  # ship name -> list of skins
    for r in rows:
        ship = r.get("角色") or r["皮肤目录"]
        ships.setdefault(ship, []).append(r)

    # ship_list.json : Dictionary<int, ShipData{ Ship, Skin, Cubism, Has Censored }>
    # key = a stable numeric id derived from the skin id
    ship_list = OrderedDict()
    for i, (ship, skins) in enumerate(ships.items()):
        first = skins[0]
        ship_list[str(i + 1)] = {
            "Ship": ship,
            "Skin": first.get("皮肤名", ""),
            "Cubism": "3",
            "Has Censored": any(s.get("和谐版", "").upper() == "TRUE" for s in skins),
        }

    # ship_skin_list.json : List<SkinData{ gid, name, skins[{ id, gid, name, type, tag[] }] }>
    skin_list = []
    for i, (ship, skins) in enumerate(ships.items(), 1):
        entries = []
        for s in skins:
            entries.append(
                {
                    "id": int(s["skin_id"]) if s["skin_id"].isdigit() else None,
                    "gid": i,
                    "name": s.get("皮肤名", ""),
                    "type": "live2d",
                    "desc": "",
                    "tag": ["live2d"],
                    "illustrator": None,
                    "voice_actor": None,
                    "painting": s["皮肤目录"],
                    "prefab": s["皮肤目录"],
                }
            )
        skin_list.append({"gid": i, "name": ship, "skins": entries})

    # voiceline.json : Dictionary<string, Dictionary<string, VoiceData{ link, line }>>
    voicelines = OrderedDict()

    files = {
        "ship_list.json": ship_list,
        "ship_skin_list.json": skin_list,
        "voiceline.json": voicelines,
    }
    for name, payload in files.items():
        path = os.path.join(OUT_DIR, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"written {path}  ({os.path.getsize(path)} bytes)")

    print(f"ships: {len(ship_list)}  skins: {len(skin_list)}")


if __name__ == "__main__":
    sys.exit(main())
