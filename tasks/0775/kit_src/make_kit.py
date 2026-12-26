"""Task 0775 – makes the M0 kit: tasks/0775/kit/FresingM0Kit-<n>.zip (and the .mcpb inside it).

    python3 tasks/0775/kit_src/make_kit.py

The tool list is read from m0_link.py (bpy stubbed) into bridge/tools.json, so the bridge's copy (the AI app asks for
the tools before Fresing Render may be open) is the add-on's own.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import types
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "kit")
KIT_N = 1


def tool_list():
    class _Any:
        def __getattr__(self, k):
            return _Any()

        def __call__(self, *a, **k):
            return _Any()
    bpy = types.ModuleType("bpy")
    bpy.types = types.SimpleNamespace(Operator=object, Menu=object)
    bpy.props = _Any()
    bpy.app = _Any()
    sys.modules["bpy"] = bpy
    sys.path.insert(0, HERE)
    import m0_link
    return [{k: t[k] for k in ("name", "kind", "description", "input_schema")} for t in m0_link.TOOLS]


def manifest(tools):
    return {
        "manifest_version": "0.3",
        "name": "fresing-render-m0",
        "display_name": "Fresing Render (M0 test link)",
        "version": f"0.0.{KIT_N}",
        "description": "Throw-away test (task 0775): lets Claude read the project open in Fresing Render on this PC "
                       "and ask for one kind of change, shown as a card you Accept or Skip in Fresing Render.",
        "author": {"name": "Fresing"},
        "license": "GPL-3.0-or-later",
        "server": {"type": "node", "entry_point": "server/index.js",
                   "mcp_config": {"command": "node", "args": ["${__dirname}/server/index.js"], "env": {}}},
        "tools": [{"name": t["name"], "description": t["description"]} for t in tools],
        "compatibility": {"platforms": ["win32", "darwin", "linux"], "runtimes": {"node": ">=16.0.0"}},
    }


def main():
    tools = tool_list()
    with open(os.path.join(HERE, "bridge", "tools.json"), "w", encoding="utf-8") as f:
        json.dump(tools, f, indent=1, ensure_ascii=False)
    shutil.copy(os.path.join(HERE, "bridge", "tools.json"), os.path.join(HERE, "fallback", "tools.json"))
    shutil.copy(os.path.join(HERE, "bridge", "bridge.py"), os.path.join(HERE, "fallback", "bridge.py"))
    os.makedirs(OUT, exist_ok=True)
    mcpb = os.path.join(OUT, "fresing-render-m0.mcpb")
    with zipfile.ZipFile(mcpb, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest(tools), indent=2))
        z.write(os.path.join(HERE, "bridge", "index.js"), "server/index.js")
        z.write(os.path.join(HERE, "bridge", "tools.json"), "server/tools.json")
    kit = os.path.join(OUT, f"FresingM0Kit-{KIT_N}.zip")
    top = f"Fresing M0 kit {KIT_N}/"
    with zipfile.ZipFile(kit, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(HERE, "Start Fresing Render with the M0 test link.bat"),
                top + "Start Fresing Render with the M0 test link.bat")
        z.write(os.path.join(HERE, "m0_link.py"), top + "m0_link.py")
        z.write(mcpb, top + "fresing-render-m0.mcpb")
        z.write(os.path.join(OUT, "OWNER-STEPS.md"), top + "OWNER-STEPS.txt")
        for n in ("Show the Claude config lines.bat", "show_config.py", "bridge.py", "tools.json"):
            z.write(os.path.join(HERE, "fallback", n), top + "fallback (only if step 2 fails)/" + n)
    print(kit, os.path.getsize(kit), "bytes;", mcpb, os.path.getsize(mcpb), "bytes")


if __name__ == "__main__":
    main()
