"""Writes invented height files with rasterio (own venv). Ground: a plane z = 100 + 1000*(lon-5) + 2000*(lat-52)."""
import sys, numpy as np, rasterio
from rasterio.transform import Affine
from rasterio.enums import Resampling
out=sys.argv[1]
W,H=361,301; d=1/3600
def z(lon,lat): return 100+1000*(lon-5)+2000*(lat-52)
def write(name, dtype="float32", point=False, southup=False, nodata=None, crs="EPSG:4326", scale=None, offset=None, unit=None, ov=False, hole=None, holeval=None, tiled=True, W=W, H=H, extra={}, ovr=Resampling.average):
    x0,y1=5-0.05,52+0.04
    tr=Affine(d,0,x0,0,-d,y1)
    if southup: tr=Affine(d,0,x0,0,d,y1-H*d)
    c,r=np.meshgrid(np.arange(W)+.5,np.arange(H)+.5); X=tr.a*c+tr.c; Y=tr.e*r+tr.f
    a=z(X,Y)
    if scale: a=(a-(offset or 0))/scale
    a=a.astype(dtype) if dtype!="int16" else np.round(a).astype(dtype)
    if hole: a[hole]=holeval
    kw=dict(tiled=tiled,blockxsize=128,blockysize=128) if tiled else {}
    with rasterio.open(f"{out}/{name}.tif","w",driver="GTiff",width=W,height=H,count=1,dtype=dtype,crs=crs,transform=tr,nodata=nodata,compress="deflate",**kw,**extra) as f:
        if point: f.update_tags(AREA_OR_POINT="Point")
        f.write(a,1)
        if scale: f.scales=(scale,); f.offsets=(offset or 0,)
        if unit: f.units=(unit,)
    if ov:
        with rasterio.open(f"{out}/{name}.tif","r+") as f: f.build_overviews([2,4],ovr)
hole=(slice(100,140),slice(150,200))
write("area"); write("point",point=True); write("southup",southup=True); write("southup_point",southup=True,point=True)
write("nan",nodata=float("nan"),hole=hole,holeval=np.nan); write("huge",nodata=-3.4028234663852886e+38,hole=hole,holeval=-3.4028234663852886e+38)
write("huge_ov",nodata=3.4e38,hole=hole,holeval=3.4e38,ov=True); write("zero_unsaid",hole=hole,holeval=0)
write("scaled","int16",scale=.01,offset=50,nodata=-32768,hole=hole,holeval=-32768); write("scaled_ov","int16",scale=.01,offset=50,ov=True)
write("ov",ov=True); write("ov_near",ov=True,ovr=Resampling.nearest); write("ov_point",ov=True,point=True)
write("ov_9999_unsaid",ov=True,hole=hole,holeval=-9999)
write("ft",unit="ft"); write("ftus",unit="US survey foot"); 
for n,c in (("crs_ft","EPSG:4326+6360"),("crs_m","EPSG:4326+3855"),("crs_ft2","EPSG:4326+8228")):
    try: write(n,crs=c)
    except Exception as e: print(n,e)
write("strip",tiled=False)
write("sparse",extra=dict(SPARSE_OK=True),nodata=0,hole=(slice(128,256),slice(128,256)),holeval=0)
write("sparse_nonodata",extra=dict(SPARSE_OK=True),hole=(slice(128,256),slice(128,256)),holeval=0)
write("f64","float64"); write("bits",extra=dict(PREDICTOR=3))
