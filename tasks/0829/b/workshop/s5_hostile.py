"""Damaged and hostile .frsurr files: does read() refuse in words, and does the list / page survive?"""
from _c import *
import zipfile, io, random, warnings, collections, struct
from fresing_render.core import workshop as W, workshop_presets as P
d=tempfile.mkdtemp(); ws=P.builtin("FACTORY",size=(20,12,6)); f=P.write(os.path.join(d,"Hall.frsurr"),ws); raw=open(f,"rb").read()
def tryit(label,data,quiet=False):
    g=os.path.join(d,"x.frsurr"); open(g,"wb").write(data)
    try: P.read(g); r="read"
    except P.PresetError as e: r="refused: "+str(e)[:90]
    except BaseException as e: r="TRACEBACK "+type(e).__name__+": "+str(e)[:90]
    try: P.picture_bytes(g)
    except BaseException as e: r+=" | picture TRACEBACK "+type(e).__name__
    if not quiet: print(label,"->",r)
    return r
c=collections.Counter(); ex={}
random.seed(1)
for i in range(1500):
    b=bytearray(raw); k=random.randrange(len(b)); b[k]^=1<<random.randrange(8)
    r=tryit("",bytes(b),True); 
    for part in r.split(" | "):
        if "TRACEBACK" in part: key=" ".join(part.split()[:3 if part.startswith("picture") else 2]); c[key]+=1; ex.setdefault(key,(k,r))
print("one bit flipped, 1500 copies:",dict(c)); print(ex)
def z(files):
    bio=io.BytesIO()
    with zipfile.ZipFile(bio,"w",zipfile.ZIP_DEFLATED) as zf:
        for n,t in files.items(): zf.writestr(n,t)
    return bio.getvalue()
J=lambda **k: json.dumps({"format":1,"kind":"workshop","name":"x","workshop":W.to_data(ws),**k})
npy=io.BytesIO(); np.lib.format.write_array_header_1_0(npy,{"descr":"<f4","fortran_order":False,"shape":(10**12,4)})
tryit("a plan_lines.npy that says 10^12 rows",z({"surroundings.json":J(plan={"file":"plan.dxf"}),"plan.dxf":"0\n","plan_lines.npy":npy.getvalue()}))
tryit("picture.png over the limit",z({"surroundings.json":J(),"picture.png":b"0"*(3*2**20)}))
tryit("a name of numbers",z({"surroundings.json":J(name=["a"])}))
tryit("deep json",z({"surroundings.json":"["*200000}))
tryit("empty file",b""); tryit("cut in half",raw[:len(raw)//2])
