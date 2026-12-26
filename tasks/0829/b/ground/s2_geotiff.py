"""Reads s2_make.py's files through core/geotiff.py, against the plane they were made from."""
import sys, glob, os, numpy as np
sys.path.insert(0, __file__.split("/tasks/")[0])
from fresing_render.core import geotiff as G, geo
loc=geo.Local(52,5)
def z(lon,lat): return 100+1000*(lon-5)+2000*(lat-52)
for f in sorted(glob.glob(sys.argv[1]+"/*.tif")):
    row=[os.path.basename(f)]
    for step in (5.,70.):
        half=1400 if step==70 else 300
        area=G.Area((-half,-half,half,half),step)
        try:
            q=G.Request(area,G.file_xy(loc.ll,4326),4326); h=G.Heights(area); h.add(G.read_file(f,q)); g=h.finish()
            X,Y=np.meshgrid(area.x0+np.arange(area.nx)*step,area.y0+np.arange(area.ny)*step); la,lo=loc.ll(X,Y)
            e=(g.z-z(lo,la))[~g.holes]; row.append(f"step {step:g}: err {e.min():+.3f} … {e.max():+.3f} m holes {g.count} copy {q.told()['spacing']:.0f} m")
        except G.HeightFileError as x: row.append("REFUSED "+str(x)[:80])
    print(" | ".join(row))
print("(1 file point = 0.56 m of height north-south, 0.28 m east-west: a half-point shift would show as 0.14-0.42 m)")
