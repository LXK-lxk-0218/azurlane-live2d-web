"""Type-check the project's C# against real Unity + Cubism assemblies.

Unity cannot run (no license), so this compiles the runtime scripts with Roslyn:
  * references: the editor's own UnityEngine*/UnityEditor DLLs + netstandard shim
  * sources: Assets/Scripts + Assets/Live2D/Cubism (runtime only) + stubs.cs
A clean result proves the patched files type-check against Unity 6000.0.30 APIs
and the bundled Cubism SDK.

Usage: python compile_check.py
"""
import glob
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

EDITOR = r"D:\Unity\6000.0.30f1\Editor"
PROJECT = r"D:\Live2D\Azure-Gravure"
OUT_DIR = r"D:\Live2D\logs\compile-check"
CSC = r"C:\Program Files\dotnet\sdk\9.0.308\Roslyn\bincore\csc.dll"

DEFINES = ";".join([
    "UNITY_EDITOR",
    "UNITY_6000_0_OR_NEWER",
    "UNITY_2021_3_OR_NEWER",
    "UNITY_STANDALONE",
    "UNITY_STANDALONE_WIN",
    "ENABLE_INPUT_SYSTEM",
])


def unity_refs():
    refs = glob.glob(os.path.join(EDITOR, r"Data\Managed\UnityEngine\*.dll"))
    # UnityEditor.dll is a facade that re-exports the module assemblies; including
    # both makes every editor type ambiguous (CS0433), so keep only the modules.
    refs = [r for r in refs if os.path.basename(r).lower() != "unityeditor.dll"]
    for shim in (
        r"Data\NetStandard\ref\2.1.0\netstandard.dll",
        r"Data\NetStandard\compat\2.1.0\shims\netstandard\netstandard.dll",
    ):
        p = os.path.join(EDITOR, shim)
        if os.path.exists(p):
            refs.append(p)
            break
    return [r for r in refs if os.path.exists(r)]


def sources():
    out = [os.path.join(OUT_DIR, "stubs.cs")]
    out += glob.glob(os.path.join(PROJECT, r"Assets\Scripts\**\*.cs"), recursive=True)
    for root, _dirs, files in os.walk(os.path.join(PROJECT, r"Assets\Live2D\Cubism")):
        low = root.lower()
        if "\\samples" in low or "\\editor" in low:
            continue
        out += [os.path.join(root, f) for f in files if f.endswith(".cs")]
    return out


def main() -> int:
    refs = unity_refs()
    srcs = sources()
    print(f"refs={len(refs)}  sources={len(srcs)}")

    rsp = os.path.join(OUT_DIR, "build.rsp")
    with open(rsp, "w", encoding="utf-8") as f:
        f.write("/nologo\n/target:library\n/langversion:latest\n/unsafe\n")
        f.write(f'/define:{DEFINES}\n')
        f.write(f'/out:"{os.path.join(OUT_DIR, "check.dll")}"\n')
        for r in refs:
            f.write(f'/reference:"{r}"\n')
        for s in srcs:
            f.write(f'"{s}"\n')

    proc = subprocess.run(
        ["dotnet", CSC, f"@{rsp}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    with open(os.path.join(OUT_DIR, "errors.txt"), "w", encoding="utf-8") as f:
        f.write(out)

    errors = [l for l in out.splitlines() if ": error " in l]
    codes = {}
    for line in errors:
        m = re.search(r"error (CS\d+)", line)
        if m:
            codes[m.group(1)] = codes.get(m.group(1), 0) + 1
    print(f"errors: {len(errors)}")
    for code, n in sorted(codes.items(), key=lambda kv: -kv[1])[:12]:
        print(f"   {code}: {n}")
    for line in errors[:15]:
        print("  ", line.strip())
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
