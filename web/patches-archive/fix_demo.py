"""Fix the two build errors introduced by the viewer patches."""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEMO = r"D:\Live2D\web\_sdk\sdk\CubismSdkForWeb-5-r.3\Samples\TypeScript\Demo\src"


def rewrite(name, pairs):
    path = os.path.join(DEMO, name)
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    for old, new in pairs:
        if old not in text:
            print(f"  {name}: pattern missing -> {old[:40]!r}")
            return False
        text = text.replace(old, new, 1)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"  {name}: fixed")
    return True


ok = rewrite(
    "lappsubdelegate.ts",
    [
        (
            "  public getLive2DManager(): LAppLive2DManager {\n    return this._live2dManager;\n  }\n\n  public getTextureManager(): LAppTextureManager {",
            "  public getTextureManager(): LAppTextureManager {",
        )
    ],
)

ok &= rewrite(
    "main.ts",
    [
        ("void import('./skins').then((m) => m.initSkinPicker());", "void initSkinPicker();"),
        (
            "import { LAppDelegate } from './lappdelegate';",
            "import { LAppDelegate } from './lappdelegate';\nimport { initSkinPicker } from './skins';",
        ),
    ],
)

sys.exit(0 if ok else 1)
