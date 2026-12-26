"""Task 0621c: close shots of the roofs on top of 0621a's look sheet (``tasks/0621/look_sheet.py``, unchanged – its
cameras plus three of the roofs': the eaves and a roof light from a drone 4 m over the hall's roof, the shop's flat
roof, and the roof light and liner seen from the hall's floor). Same arguments as the look sheet:

    ~/venv/bin/python tasks/0621c/roof_shots.py --out /tmp/rs --sets hall,shed --cams roof_eaves,roof_flat,roof_up
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(os.path.dirname(HERE), "0621", "look_sheet.py")

CAMS = {   # name: (location, target, lens, exposure) – the example workshop: hall 26 x 22 m, eaves 9 m, shop flat 6 m
    "roof_eaves": ((3.0, -6.5, 13.5), (9.0, 4.0, 9.4), 30.0, 0.0),
    "roof_flat": ((29.0, -5.0, 11.0), (34.0, 8.0, 6.1), 30.0, 0.0),
    "roof_up": ((13.0, 9.0, 1.7), (13.0, 3.5, 9.3), 22.0, 1.6),
}

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(SHEET))
    import look_sheet  # noqa: E402
    look_sheet.CAMS.update(CAMS)
    sys.argv[0] = SHEET
    look_sheet.main()
