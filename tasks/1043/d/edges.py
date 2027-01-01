"""Measure longitudinal strip boundaries on the invented review reaches, both sides."""
import math
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core import waterway_banks as wb

LINE = [(0, 0), (42, 0), (76, 8), (108, 25)]


def metrics(points):
    delta = np.diff(points, axis=0)
    lengths = np.linalg.norm(delta, axis=1)
    unit = delta/lengths[:, None]
    angles = np.rad2deg(np.arccos(np.clip((unit[1:]*unit[:-1]).sum(axis=1), -1., 1.)))
    runs = np.split(lengths, np.flatnonzero(angles > 1e-4)+1)
    return lengths.max(), max(map(sum, runs)), angles.max()


def measure(name):
    p = wb.build('reach', LINE, {'bank': name, 'width': 13}, style='town', detail='near')
    bands = ['bed', 'toe', 'wet', 'stain', 'crest']
    if name == 'sheet':
        bands.append('cap face')
    bands += ['shoulder', 'path', 'land', 'skirt']
    results = {}
    for side in ('left', 'right'):
        mesh = next(m for m in p.pieces if m.name == 'reach/start/'+side)
        # Each span writes its strips first, then its individual masonry etc.
        # Recover the start of the next span by the first submerged bed quad.
        offset = 0
        lines = {k: [] for k in bands}
        for length in np.linalg.norm(np.diff(LINE, axis=0), axis=1):
            count = math.ceil(length/.22)
            offset = mesh.looks.index('mud', offset)
            while mesh.vertices[list(mesh.faces[offset]),2].min() > -1:
                offset = mesh.looks.index('mud', offset+1)
            for i, label in enumerate(bands):
                if label == 'skirt':
                    offset = mesh.looks.index('mud', offset)
                indices = mesh.faces[offset:offset+count]
                quads = mesh.vertices[np.asarray(indices)]
                if side == 'right':
                    quads = quads[:,::-1]
                if not i:
                    lines[label].extend(quads[:,0])
                    lines[label].append(quads[-1,1])
                    continue
                lines[label].extend(quads[:,3])
                lines[label].append(quads[-1,2])
                offset += count
        for label, points in lines.items():
            points = np.asarray(points)
            keep = np.r_[True, np.linalg.norm(np.diff(points, axis=0),axis=1) > 1e-6]
            values = metrics(points[keep])
            results[label] = np.maximum(results.get(label, (0,0,0)), values)
    return results


if __name__ == '__main__':
    print("""# At boat height

Both sides of the eight near banks shown on the [page](../../1043_page/d/README.md).
Each row takes the larger value from the two banks. Pitch is the longest mesh edge
along that boundary. Run joins collinear pieces within 0.0001°. Turn is the sharpest
change of direction in 3D. A machined wall or straight towpath can stay straight
between surveyed bends. Transverse ends, individual blocks and hardware are excluded.
Reproduce with `~/venv/bin/python tasks/1043/d/edges.py` from the checkout.

| Bank | Boundary | Pitch m | Run m | Turn ° |
|---|---|---:|---:|---:|""")
    for bank in ('brick', 'sheet', 'stone', 'timber', 'concrete', 'gabion', 'reed', 'asphalt'):
        for label, (edge, run, turn) in measure(bank).items():
            print(f'| {bank} | {label} | {edge:.3f} | {run:.3f} | {turn:.2f} |')
