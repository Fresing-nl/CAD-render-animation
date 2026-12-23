"""The Simple page / the menu's tooltip with a damaged saved workshop picked"""
from _c import *
sc=app()
from fresing_render.core import workshop_presets as P
from fresing_render.blender import maker_presets as MS, ops_maker_presets as OP
d=tempfile.mkdtemp(); f=P.write(os.path.join(d,"Hall 3.frsurr"),P.builtin("FACTORY",size=(20,12,6)))
b=bytearray(open(f,"rb").read()); b[275]^=1
import zlib
for k in range(150,1500):
    c=bytearray(open(f,"rb").read()); c[k]^=1; open(os.path.join(d,"y.frsurr"),"wb").write(c)
    try: P.read(os.path.join(d,"y.frsurr"))
    except zlib.error: b=c; break
    except Exception: pass
open(f,"wb").write(b); e=MS.Entry(f,"Hall 3","mine","Mine",path=f)
for name,fn in (("the page's line (about)",lambda:OP.about(e)),("Make the workshop / Use (load)",lambda:MS.load(e,sc))):
    try: print(name,fn())
    except (P.PresetError,OSError,ValueError) as x: print(name,"said:",x)
    except Exception as x: print(name,"TRACEBACK",type(x).__module__,type(x).__name__,x)
