"""python shot.py <rock|wheels> <frame> <out.png> [w h samples] – one still, Cycles on the processor."""
import sys,time,scenes,bpy;ms=scenes
c,f,out=sys.argv[1],int(sys.argv[2]),sys.argv[3]; w,h,sm=(list(map(int,sys.argv[4:7]))+[640,360,16][len(sys.argv[4:7]):])
view=sys.argv[7] if len(sys.argv)>7 else 'main'
import os
t=time.time(); sc,W,i=getattr(scenes,c)(); print('set-up s',round(time.time()-t,1),type(W.p).__name__)
ms.light(sc,(w,h),sm); x,y=i['at'];z=i['level']
V={('pile','main'):((x+3.4,y-3.6,z+1.5),(x+.9,y+.1,z),30),('hull','main'):((x+3.6,y-6.2,z+2.6),(x+.6,y+.2,z),30),('rock','main'):((x+4.2,y-4.4,z+2.0),(x+1.2,y+.2,z),30),('rock','top'):((x+3,y-.01,z+13),(x+3,y,z),30),('rock','close'):((x-1.5,y-2.6,z+1.0),(x+.4,y+.1,z),32),
 ('wheels','main'):((x+6.0,y+5.2,z+2.1),(x-.2,y+.3,z+.1),32),('wheels','top'):((x+1,y-.01,z+15),(x+1,y,z),30)}[(c,view)]
ms.camera(sc,*V)
t=time.time();sc.frame_set(f);print('to frame s',round(time.time()-t,1),W.times,'drops',len(W.p.drops.r),'MB',W.bytes()/1e6)
import numpy as np
p=W.p;print('h',p.h.min(),p.h.max(),'u',np.abs(p.u).max(),'d',(p.surface()-p.app)[p.h>.01].min(),(p.surface()-p.app)[p.h>.01].max(),'foam',p.foam.mean())
sc.render.filepath=out;t=time.time();bpy.ops.render.render(write_still=True);print('render s',round(time.time()-t,1))
