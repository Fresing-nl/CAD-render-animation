"""Two shrouds overlapping by 65 mm at the driving position."""
import numpy as np
from .driver_controls import box, rod


def draw(ps, start, end, mat):
    axis = end - start
    u = axis/np.linalg.norm(axis)
    mid = (start+end)/2
    ps.extend([rod("COLUMN SLIDE", "steel", [start, end], 27),
               rod("UPPER SHROUD", mat, [start, mid+32.5*u], [48, 52], 24),
               rod("LOWER SHROUD", "black", [mid-32.5*u, end], [56, 64], 24),
               rod("SHROUD LIP", "grey", [mid-33*u, mid-27*u], 58, 24),
               box("PIVOT HOUSING", mat, end, (92, 185, 78), 22, 3),
               rod("COLUMN PIVOT", "steel", [end+[0, -95, 0], end+[0, 95, 0]], 17, 18)])
