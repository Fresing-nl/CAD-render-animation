import sys,math,time; sys.path.insert(0,sys.argv[1]); import numpy as np, soil, tools_shapes as TS
np.seterr(all='raise',under='ignore'); w=sys.argv[2]
def M(x,y=0,z=0,yaw=0):
    A=np.eye(4); c,s=math.cos(yaw),math.sin(yaw); A[:2,:2]=[[c,-s],[s,c]]; A[:3,3]=(x,y,z); return A
def books(s): return abs(s.f.volume()-(s.swollen-s.packed-s.taken))
if w=="blade":
    for th in (.005,.1,.6):
        f=soil.Field(soil="Dry sand"); s=soil.Sim(f,[soil.Tool(*TS.box(th,3.0,1.0,(0,0,.4)))]); 
        for k in range(51): s.step([M(.04*k)],.04)
        g=f.read(20,-10,60,10)[0]; full=f.read(-80,-100,200,100)[0]
        print("blade %.3f thick: left on the cut (0 = clean) mean %.3f m; heap %.2f m; books %.1e"%(th,float((g+.1).mean()),full.max(),books(s)))
if w=="big":
    for k in (1,2,3,5):
        v,t=TS.plough(); f=soil.Field(soil="Dry sand"); s=soil.Sim(f,[soil.Tool(v*k,t)]); T=time.time(); n=0
        for i in range(int(50)): s.step([M(.04*i*max(1,k/2))],.04); n+=1
        ms=(time.time()-T)/n*1000
        S=f.read(-300,-300,500,300)[0]; hi=float(S.max())
        for i in range(50): s.step([None],.04)
        S=f.read(-300,-300,500,300)[0]; print("plough x%d (top %.1f m, depth %.1f): heap %.2f moving, %.2f after 2 s, trench %.2f; %.0f ms; books %.1e awake %d"%(k,(v[:,2].max())*k,-v[:,2].min()*k,hi,S.max(),S.min(),ms,books(s),len(s.awake)))
if w=="steep":
    for so,d in (("Mud",12),("Dry sand",35),("Gravel",45)):
        f=soil.Field(lambda x,y:x*math.tan(math.radians(d)),soil=so); s=soil.Sim(f,[soil.Tool(*TS.plough())]); T=time.time()
        for i in range(25): s.step([M(.04*i,z=.04*i*math.tan(math.radians(d)))],.04)
        a=len(f.tiles); 
        for i in range(50): s.step([None],.04)
        print(so,d,"deg: tiles",a,"->",len(f.tiles),"awake",len(s.awake),"s %.1f"%(time.time()-T),"books %.1e"%books(s))
if w=="heap":
    for so in soil.SOILS:
        for shape in ("tall","low"):
            f=soil.Field(soil=so); a0=.5; H=1.0 if shape=="tall" else .4
            i,j=np.meshgrid(np.arange(-80,80),np.arange(-80,80)); R=np.hypot(i+.5,j+.5)*.025
            S=np.where(R<a0,H,0).astype(np.float32); f.write(-80,-80,S,S.copy(),S>=0); s=soil.Sim(f); 
            for t in list(f.tiles): s.awake[t]=0
            v0=f.volume(); n=0
            while s.awake and n<400: s.step([],.04); n+=1
            S=f.read(-240,-240,240,240)[0]; row=S[240]; gy,gx=np.gradient(S,.025); sl=np.degrees(np.arctan(np.hypot(gx,gy))); m=(S>.05)&(S<S.max()*.8)
            i,j=np.meshgrid(np.arange(-240,240),np.arange(-240,240)); out=np.hypot(i,j)[S>.01].max()*.025
            print("%-8s column r .5 h %.1f: set slope %.0f, measured %.1f deg (mean of the flank); height %.2f; run-out %.2f m = %.2f x r (a=%.1f); %.1f s; volume %.5f"%(so,H,soil.SOILS[so].slope,sl[m].mean() if m.any() else 0,S.max(),out-a0,(out-a0)/a0,H/a0,n*.04,f.volume()/v0))
