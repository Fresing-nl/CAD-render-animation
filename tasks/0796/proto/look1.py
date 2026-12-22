import sys,numpy as np;from check_known import *;from pic import *
OUT=sys.argv[2]
def tow(U,h,L,D=None):
    dx=.1;p=flat(320,160,dx,h);b=FP.Body(shapes.hull(L,.5,D or min(.12,h*.4),1.,.04))
    for f in range(int(22/U*24)): p.frame([(b,M(5+U*f/24,8.),(U,0))],spray=False)
    np.savez(OUT+'.npz',z=p.waves.z,s=p.surface()-p.s0); return p
def pil(U):
    p=flat(192,192,.05,.6,U,.025);b=FP.Body(shapes.cylinder(.4,-3,2,.02))
    for f in range(24*7):p.frame([(b,M(3.2,4.8),(0,0))])
    return p
c=sys.argv[1]
p={'k1':lambda:tow(2,4,2),'k2':lambda:tow(3,.3,1,.03),'k3':lambda:tow(4.5,.3,1,.03),'p':lambda:pil(1.2)}[c]()
s=p.surface()-p.s0
a=[shade(s,p.dx,p.Tw,gain=12 if c[0]=='k' else 4)]
if c=='k1':a.append(shade(p.waves.z*p.show,p.dx,p.Tw,gain=12))
if c=='p':a.append(shade(s,p.dx,p.Tw,p.foam))
png(OUT+'.png',np.repeat(np.repeat(np.concatenate(a,0 if c[0]=='k' else 1),2,0),2,1));print(c,s.min(),s.max())
