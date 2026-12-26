"""quick.py kind [a=b,c=d] …: hits + loose of each set of choices (every size when none is said) at rest, all ends of all moves; 4 processes, one line per finding."""
import collections
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'tests')]
def main():
    import bpy, earth_check as E
    from concurrent.futures import ProcessPoolExecutor
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import machine_frame as F
    kind=sys.argv[1]; m=F.module('machine',kind); jobs=[]
    sets=[dict(q.split('=') for q in a.split(',')) for a in sys.argv[2:]] or [{'size':k.id} for k in m.sizes]
    d=V.design('machine_'+kind)
    for c in sets:
        sp=V.new(d.kind,design=d.id)
        for k,v in c.items(): sp=V.change(sp,**{k:v})
        ids=[q.id for q in F.FRAME.layout(sp).rig.moves]
        jobs+=[(kind,(c,p)) for p in [{},*({q:u} for q in ids for u in (0,1)),{q:1 for q in ids},{q:0 for q in ids}]]
    bad=collections.defaultdict(list)
    with ProcessPoolExecutor(int(os.environ.get('EARTH_JOBS', '4'))) as ex:
        for said,pose,cl,h,lo in ex.map(E.look,jobs,chunksize=1):
            c=' '.join(f'{k}={v}' for k,v in said.items())
            for x in cl: bad['NOT '+x].append((0,c,pose))
            for a,b in h: bad['HIT '+a].append((b,c,pose))
            for a,b in lo: bad['LOOSE '+a].append((b,c,pose))
    print(len(jobs),'looked at')
    for k,v in sorted(bad.items(),key=lambda q:-len(q[1])): print(len(v),k,*max(v,key=lambda q:q[0]))
if __name__=='__main__': main()
