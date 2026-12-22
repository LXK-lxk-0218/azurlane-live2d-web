"""Check that every dependency in Packages/manifest.json can be satisfied.

Bundled packages ship inside the editor (BuiltInPackages); git URLs need network;
registry packages need packages.unity.com (probed with HTTP HEAD).
"""
import json
import os
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\Live2D"
MANIFEST = os.path.join(ROOT, "Azure-Gravure", "Packages", "manifest.json")
EDITOR = r"D:\Unity\6000.0.30f1\Editor\Data\Resources\PackageManager\BuiltInPackages"


def registry_ok(pkg: str, ver: str) -> str:
    url = f"https://packages.unity.com/{pkg}/-/{pkg}-{ver}.tgz"
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return f"HTTP {r.status}"
    except Exception as exc:  # noqa: BLE001
        code = getattr(exc, "code", None)
        return f"HTTP {code}" if code else f"ERR {exc}"


def main() -> int:
    man = json.load(open(MANIFEST, encoding="utf-8"))
    bundled = {}
    for name in os.listdir(EDITOR):
        pj = os.path.join(EDITOR, name, "package.json")
        if os.path.isfile(pj):
            bundled[name] = json.load(open(pj, encoding="utf-8")).get("version")

    ok, git_urls, need_registry, mismatched = [], [], [], []
    for name, ver in man["dependencies"].items():
        if not isinstance(ver, str):
            continue
        if ver.startswith("file:"):
            local = ver[5:].replace("/", os.sep)
            if os.path.isfile(os.path.join(local, "package.json")):
                ok.append(name)
            else:
                mismatched.append((name, ver, "本地目录缺少 package.json"))
            continue
        if ver.startswith("http"):
            git_urls.append(name)
        elif name.startswith("com.unity.modules."):
            ok.append(name)
        elif name in bundled:
            (ok if bundled[name] == ver else mismatched).append((name, ver, bundled[name]))
        else:
            need_registry.append((name, ver))

    print(f"内置包直接满足: {len(ok)}")
    print(f"git 依赖（需 GitHub）: {len(git_urls)}")
    for g in git_urls:
        print("   ", g)
    print(f"需从 registry 下载: {len(need_registry)}")
    bad = 0
    for name, ver in need_registry:
        status = registry_ok(name, ver)
        flag = "OK " if status == "HTTP 200" else "!! "
        if status != "HTTP 200":
            bad += 1
        print(f"    {flag}{name} {ver} -> {status}")
    print(f"版本不匹配（内置版本不同）: {len(mismatched)}")
    for m in mismatched:
        print("   ", m)
    return 0 if bad == 0 and not mismatched else 1


if __name__ == "__main__":
    sys.exit(main())
