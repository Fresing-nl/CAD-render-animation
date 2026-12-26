"""Task 0775 fallback: prints the lines for Claude Desktop's claude_desktop_config.json that start the Python bridge
with Fresing Render's own Python (run by "Show the Claude config lines.bat")."""
import json
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
cfg = {"mcpServers": {"fresing-render-m0": {"command": sys.executable,
                                            "args": [os.path.join(here, "bridge.py")]}}}
print(json.dumps(cfg, indent=2))
