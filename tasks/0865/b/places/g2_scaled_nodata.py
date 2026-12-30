"""0834g: a height file of whole numbers with a SCALE whose empty places hold -9999 or -32768 and are not marked."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)))
import numpy as np
from fresing_render.core.geotiff import _metres
for scale, raw in ((1.0, -9999), (1.0, -32768), (0.1, -9999), (0.1, -32768), (0.01, -9999), (0.01, -32768), (0.001, -9999)):
    print(f"scale {scale:<6} stored {raw:7d} -> height {_metres(np.array([raw, 123], np.int16), None, scale)[0]}")
