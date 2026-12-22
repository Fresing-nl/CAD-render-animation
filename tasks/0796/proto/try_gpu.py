import sys,os,time;sys.path.insert(0,os.path.dirname(__file__))
import bpy, numpy as np, gpu
try: gpu.init()
except Exception as e: print(e)
import flowpatch as FP, flow_gpu as FG, shapes
from try1 import M
def mk(cls,n,m,dx,h=0.6,U=1.2,man=0.03,**k):
    X=(np.arange(n)+.5)*dx;S=(man*U/h**(2/3))**2
    s=np.broadcast_to(-S*X,(m,n)).astype('f');b=s-h
    return cls(0,0,dx,b,s,np.full((m,n+1),U),np.zeros((m+1,n)),manning=man,**k)
b=FP.Body(shapes.cylinder(0.4,-2,1,0.02))
for wv in (False,):
    A=mk(FP.Patch,256,128,.05,waves=wv);B=mk(FG.GpuPatch,256,128,.05,waves=wv)
    ta=tb=0
    for f in range(60):
        t=time.perf_counter();A.frame([(b,M(4,3.2),(0,0))]);t1=time.perf_counter();B.frame([(b,M(4,3.2),(0,0))]);t2=time.perf_counter()
        if f: ta+=t1-t;tb+=t2-t1
        if f in(0,5,20,59): print(f,'max |h diff|',np.abs(A.h-B.h).max(),'u',np.abs(A.u-B.u).max(),'foam',np.abs(A.foam-B.foam).max(),A.foam.mean(),'c',np.abs(A.c[0]-B.c[0]).max(), 'front',(B.surface()-B.s0)[64,60:72].max())
    print('ms numpy %.1f  llvmpipe %.1f'%(ta/59e-3,tb/59e-3))
for n in (256,512,1024):
    continue
    P=mk(FG.GpuPatch,n,n,12.8/n,waves=False); ts=[]
    for f in range(8 if n<1024 else 4):
        P._run(P.T,P.T,10,1e-3,False); t=time.perf_counter(); P._run(P.T,P.T,10,1e-3,False); ts.append(time.perf_counter()-t)
    print(n,'10 steps ms',1e3*min(ts))
