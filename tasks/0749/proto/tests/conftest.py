import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(PROTO, "..", "..", ".."))
for p in (PROTO, REPO):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
os.environ.setdefault("FRESING_NO_USAGE", "1")
os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ.setdefault("FRESING_SELFTEST_NO_GPU", "1")
