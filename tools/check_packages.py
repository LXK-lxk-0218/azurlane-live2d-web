import json
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

PACKAGES = [
    ("com.unity.render-pipelines.universal", "17."),
    ("com.unity.2d.animation", "10."),
    ("com.unity.inputsystem", "1."),
    ("com.unity.ugui", "2."),
]

for name, prefix in PACKAGES:
    try:
        with urllib.request.urlopen(f"https://packages.unity.com/{name}", timeout=40) as r:
            data = json.load(r)
    except Exception as exc:  # noqa: BLE001
        print(f"{name}: ERR {exc}")
        continue
    versions = data.get("versions", {})
    hits = {k: v for k, v in versions.items() if k.startswith(prefix)}
    print(f"{name}: total versions={len(versions)}, matched={len(hits)}")
    for k in sorted(hits, key=lambda s: [int(x) for x in s.split(".")[:3]])[-4:]:
        v = hits[k]
        print(f"   {k:10} unity={v.get('unity')} release={v.get('unityRelease')}")
