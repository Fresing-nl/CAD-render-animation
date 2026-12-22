"""0796: the flow against what is known. One case per call: python check_known.py <case> -> one JSON line."""
import json,sys,time,math,numpy as np
import flowpatch as FP, shapes, os
for kv in filter(None, os.environ.get('SETT', '').split(',')): k_, v_ = kv.split('='); setattr(FP, k_, float(v_))
from try1 import M
F=np.float32
def flat(n,m,dx,h,U=0.,man=0.0,closed=False,**k):
    X=(np.arange(n)+.5)*dx; S=(man*U/h**(2/3))**2
    s=np.broadcast_to(-S*X,(m,n)).astype(F)
    return FP.Patch(0,0,dx,s-h,s,np.full((m,n+1),U),np.zeros((m+1,n)),manning=man,closed=closed,**k)
def closed_box():
    p=flat(128,128,.05,.4,closed=True,waves=False); V=p.volume(); b=FP.Body(shapes.wheel(.4,.25,.02)); w=[]
    for f in range(96):
        a=f/96*2*math.pi*3; x,y=3.2+1.8*math.cos(a),3.2+1.8*math.sin(a); v=1.8*3*2*math.pi/4
        p.frame([(b,M(x,y,.4-.4),(-v*math.sin(a),v*math.cos(a)))]); w.append(p.volume()+p.drops.volume()+p.drops.lost-V)
    return dict(case='closed box, a wheel driven round at 8.5 m/s, 4 s',water_m3=round(V,3),worst_change_share=float(np.abs(w).max()/V),drops=len(p.drops.r),min_depth=float(p.h.min()),finite=bool(np.isfinite(p.u).all()))
def dam():
    # Ritter: dry bed dam break, h at the dam 4/9 h0, front 2 sqrt(g h0)
    n=400;dx=.02;h0=.3; b=np.zeros((9,n),F); s=np.where(np.arange(n)*dx<4,h0,0).astype(F)*np.ones((9,1),F)
    p=FP.Patch(0,0,dx,b,s,manning=0,closed=True,waves=False,hold=False)
    T=0.8
    for f in range(int(T*24)): p.frame(spray=False)
    T=int(T*24)/24; c=math.sqrt(9.81*h0); x=(np.arange(n)+.5)*dx-4
    ex=np.clip((2*c-x/T)**2/(9*9.81),0,h0); ex[x>2*c*T]=0; ex[x<-c*T]=h0
    e=p.h[4]-ex
    return dict(case='dam break on a dry bed (Ritter)',mean_error_mm=float(np.abs(e).mean()*1e3),depth_at_dam=float(p.h[4][np.abs(x)<.02].mean()),theory_at_dam=h0*4/9)
def pile(dx,U,h=.6,r=.4):
    n=int(9.6/dx);m=int(9.6/dx)
    p=flat(n,m,dx,h,U,.025,waves=False); b=FP.Body(shapes.cylinder(r,-3,2,dx*.4)); a=[];sd=[]
    for f in range(24*16):
        p.frame([(b,M(3.2,4.8),(0,0))],spray=False)
        if f>=72:
            s=p.surface()-p.s0; j=m//2; i0=int(3.2/dx); k=int(r/dx)
            a.append((s[j-2:j+2,i0-k-int(.15/dx):i0-k].max(),s[j-2:j+2,i0+k+1:i0+k+int(.3/dx)].min())); sd.append(p.v[j,int(5.2/dx)])
    a=np.array(a); sd=np.array(sd)-np.mean(sd); ft=np.abs(np.fft.rfft(sd*np.hanning(len(sd)),4096)); fr=np.fft.rfftfreq(4096,1/24.); per=1/fr[ft.argmax()]
    return dict(case=f'pile {2*r} m in {U} m/s, {h} m deep, cells {dx*100:g} cm',rise_mm=float(a[:,0].mean()*1e3),stagnation_mm=U*U/19.62*1e3,behind_mm=float(a[:,1].mean()*1e3),swing=float(sd.std()),strouhal=(2*r/per/U if per else None))
def wave_angle(U,h,L,D):
    """a small body towed along a still, equally deep lake: the V's half angle from the drawn surface"""
    dx=.1;n,m=320,160
    p=flat(n,m,dx,h); b=FP.Body(shapes.hull(L,.5,D,1.,.04))
    for f in range(int(22/U*24)):
        x=5+U*f/24
        p.frame([(b,M(x,8.),(U,0))],spray=False)
    s=p.surface()-p.s0; X=(np.arange(n)+.5)*dx; ys=[];ds=[]
    # the V's outer edge: at each distance behind the bow the farthest place with a third of that section's highest crest
    for d in np.arange(3,min(13,x-3),.1):
        i=int((x+L/2-d)/dx); r=np.abs(s[84:,i-1:i+2]).max(1); k=np.nonzero(r>.33*r.max())[0]
        ys.append((k.max()+4.5)*dx); ds.append(d)
    ds,ys=np.array(ds),np.array(ys); k=ys<6.0
    ang=math.degrees(math.atan(np.polyfit(ds[k],ys[k],1)[0]))
    Fr=U/math.sqrt(9.81*h); th=math.degrees(math.asin(1/Fr)) if Fr>1 else 19.47
    return dict(case=f'towed body {L} m long at {U} m/s, {h} m deep',depth_froude=round(Fr,2),angle=ang,theory=th)
C=dict(box=closed_box,dam=dam,p5=lambda:pile(.05,1.2),p10=lambda:pile(.1,1.2),p5s=lambda:pile(.05,.6),p5f=lambda:pile(.05,2.0),k1=lambda:wave_angle(2.,4.,2.,.12),k2=lambda:wave_angle(3.,.3,1.,.03),k3=lambda:wave_angle(4.5,.3,1.,.03))
if __name__=="__main__":
  t=time.time();r=C[sys.argv[1]]();r['s']=round(time.time()-t,1);print(json.dumps(r))
