"""Point the project's git package dependencies at the local clones.

GitHub was unreachable from this machine when the import ran, so the six
`https://github.com/...git` entries in Packages/manifest.json are rewritten to
`file:` paths under D:\\Live2D\\packages (cloned through a mirror proxy).

Usage:
    python vendor_packages.py           # switch to local file: paths
    python vendor_packages.py --restore # put the git URLs back
"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

MANIFEST = r"D:\Live2D\Azure-Gravure\Packages\manifest.json"
BASE = "file:D:/Live2D/packages"

LOCAL = {
    "com.cysharp.unitask": f"{BASE}/UniTask/src/UniTask/Assets/Plugins/UniTask",
    "com.gilzoide.serializable-collections": f"{BASE}/SerializableCollections",
    "com.greenbamboogames.playablegraphmonitor": f"{BASE}/PlayableGraphMonitor",
    "com.yasirkula.dynamicpanels": f"{BASE}/DynamicPanels",
    "com.yasirkula.ingamedebugconsole": f"{BASE}/InGameDebugConsole",
    "com.yasirkula.simplefilebrowser": f"{BASE}/SimpleFileBrowser",
}

REMOTE = {
    "com.cysharp.unitask": "https://github.com/Cysharp/UniTask.git?path=src/UniTask/Assets/Plugins/UniTask",
    "com.gilzoide.serializable-collections": "https://github.com/gilzoide/unity-serializable-collections.git",
    "com.greenbamboogames.playablegraphmonitor": "https://github.com/SolarianZ/UnityPlayableGraphMonitorTool.git",
    "com.yasirkula.dynamicpanels": "https://github.com/yasirkula/UnityDynamicPanels.git",
    "com.yasirkula.ingamedebugconsole": "https://github.com/yasirkula/UnityIngameDebugConsole.git",
    "com.yasirkula.simplefilebrowser": "https://github.com/yasirkula/UnitySimpleFileBrowser.git",
}


def main() -> int:
    restore = "--restore" in sys.argv
    mapping = REMOTE if restore else LOCAL
    with open(MANIFEST, encoding="utf-8") as f:
        data = json.load(f)

    changed = []
    for name, value in mapping.items():
        if name in data["dependencies"] and data["dependencies"][name] != value:
            data["dependencies"][name] = value
            changed.append(name)

    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"{'restored' if restore else 'vendored'} {len(changed)} entries")
    for c in changed:
        print("   ", c, "->", mapping[c])
    return 0


if __name__ == "__main__":
    sys.exit(main())
