"""0668 area E – 0525 narrowed Every (minutes) from 1-60 to 1-30. A settings file written before it with 45 min:
what does the next start put in? Run: python3 tasks/0668/E_settings/minutes_45.py (plain Python, no Blender)."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from fresing_render.core import settings_file as sf
p = os.path.join(tempfile.mkdtemp(), sf.FILE_NAME)
json.dump({"format": "fresing-settings", "version": sf.VERSION, "settings": {"backup_minutes": 45}}, open(p, "w"))
res = sf.read(p, {"backup_minutes": sf.Kind("int", 5, 1, 30)})
print("found:", res.found, "| value used:", res.values.get("backup_minutes", "default 5"), "| notes:", res.notes)
