import sys,time,numpy as np
from flowpatch import *; import shapes
def M(x,y,z=0):
    m=np.eye(4);m[:3,3]=(x,y,z);return m
def channel(n=256,m=128,dx=0.05,h=0.6,U=1.2,slope=None,man=0.03,**k):
    # straight channel along x, uniform flow
    X=(np.arange(n)+.5)*dx
    S=(man*U/h**(2/3))**2
    s=np.broadcast_to(-S*X,(m,n)); b=s-h
    return Patch(0,0,dx,b,s,np.full((m,n+1),U),np.zeros((m+1,n)),manning=man,**k)
if __name__=="__main__":
    p=channel()
    for _ in range(24): p.frame()
    print('empty river 1 s: max diff',np.abs(p.surface()-p.s0).max(),'u',np.abs(p.u-p.u0).max(),'sub',p.nsub)
    p=channel(); b=Body(shapes.cylinder(0.4,-2,1,0.02))
    ts=[]
    for f in range(24*8):
        t=time.perf_counter();p.frame([(b,M(4,3.2),(0,0))]);ts.append(time.perf_counter()-t)
        if f%48==47:
            s=p.surface()-p.s0; j=64
            print(f+1,'front',s[j,60:72].max().round(3),'behind',s[j,88:100].min().round(3),'v^2/2g',1.2**2/2/9.81,'vmax',np.abs(p.v).max(),'sub',p.nsub,'drops',len(p.drops.r),'foam',p.foam.sum(), 'finite',np.isfinite(p.h).all())
    print('ms/frame 256x128',1e3*np.median(ts))
