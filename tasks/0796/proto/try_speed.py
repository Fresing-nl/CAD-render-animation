import time,sys,numpy as np, flowpatch as FP, shapes
from try1 import channel,M
if len(sys.argv)>1: FP.THREADS=int(sys.argv[1])
b=FP.Body(shapes.cylinder(0.4,-2,1,0.02))
p=channel()
for f in range(5):p.frame([(b,M(4,3.2),(0,0))])
a=p._step(1e-3,strips=False);c=p._step(1e-3)
print('strips == whole:',all((x==y).all() for x,y in zip(a,c)))
import cProfile,pstats
for n in (128,256):
    p=channel(n=n,m=n,dx=12.8/n); ts=[];st=[]
    for f in range(12):
        t=time.perf_counter();p.frame([(b,M(4,6.4),(0,0))]);ts.append(time.perf_counter()-t)
        t=time.perf_counter();p._step(1e-3);st.append(time.perf_counter()-t)
    print(FP.THREADS,'threads',n,'frame ms %.1f'%(1e3*np.median(ts)),'step ms %.2f'%(1e3*np.median(st)),'sub',p.nsub)
