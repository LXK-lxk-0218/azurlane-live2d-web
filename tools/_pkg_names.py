import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

base = r"D:\Live2D\packages"
paths = {
    "UniTask": r"src\UniTask\Assets\Plugins\UniTask",
    "SerializableCollections": "",
    "PlayableGraphMonitor": "",
    "DynamicPanels": "",
    "InGameDebugConsole": "",
    "SimpleFileBrowser": "",
}
for k, sub in paths.items():
    p = os.path.join(base, k, sub, "package.json")
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    print(f"{k:24} name={d.get('name'):45} version={d.get('version')}")
