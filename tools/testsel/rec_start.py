"""Started by the .pth line (rec.install_pth): the recorder as the module ``testsel_rec``, once per process."""
import importlib.util
import os
import sys

_s = importlib.util.spec_from_file_location("testsel_rec", os.path.join(os.path.dirname(os.path.abspath(__file__)), "rec.py"))
_m = importlib.util.module_from_spec(_s)
sys.modules["testsel_rec"] = _m
_s.loader.exec_module(_m)
try:
    _m.begin()
except Exception as _e:  # noqa: BLE001
    sys.stderr.write(f"fr_deps: not recording ({_e})\n")
