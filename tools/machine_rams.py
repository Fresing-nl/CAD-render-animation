"""rams.py kind … : every cylinder of every size: shortest, longest, tubes; what does not go."""
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'tests')]
import bpy
from earth_sheet import layout
for a in sys.argv[1:]:
    kind,*ch=a.split(':'); ch=dict(c.split('=') for c in ch)
    from fresing_render.core.vehicles import machine_frame as F
    m=F.module('machine',kind)
    for k in m.sizes:
        if 'size' in ch and ch['size']!=k.id: continue
        sp,_=layout(kind,k.id,**{q:v for q,v in ch.items() if q!='size'}); L=F.FRAME.layout(sp)
        sz=L.size() if hasattr(L,'size') else None
        print(a,k.id,'|',sz, '|',[c.text for c in L.clashes])
        for r in L.rig.rams:
            lo,hi=L.rig.sizes()[r.id]; n=L.rig.rods(r,lo,hi)
            print('   ',r.id,round(lo,2),round(hi,2),'x%.2f'%(hi/lo),'TUBES %d'%n if n!=1 else '')
