"""Task 0572: puts the prototype's numbers of the owner's example into the pick page (``var EXAMPLE = …``).
Run from the repository root: ``~/venv/bin/python tasks/0572/make_page_data.py``."""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lead_compose as C  # noqa: E402
from test_lead_compose import crane  # noqa: E402

lib = crane()
vals = {str(p): {j: round(v, 12) for j, v in C.values(lib["Set up for work"], p, lib).items()} for p in range(101)}
data = json.dumps({"lead motion": "Set up for work", "values": vals}, separators=(",", ":"))
page = os.path.join(os.path.dirname(HERE), "0572_page", "index.html")
s = open(page, encoding="utf-8").read()
s, n = re.subn(r"/\*EXAMPLE\*/.*?/\*END\*/", lambda m: "/*EXAMPLE*/" + data + "/*END*/", s, flags=re.S)
assert n == 1
open(page, "w", encoding="utf-8").write(s)
print("written", len(data), "bytes")
