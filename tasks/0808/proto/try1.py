import json, math, time, sys
from loops import *
geo=json.load(open('/root/work0808/models/geo.json'))
lp=swash(geo['swash'])
print([(f,[t.name for t in ts]) for f,ts in lp.blocks], lp.size)
lp.solve({"Height":0.03}); print({k:round(math.degrees(v),4) for k,v in lp.v.items()}, lp.margin())
lp.solve({"Tilt X":math.radians(8)})
t=time.perf_counter(); N=360; s0,n0=lp.steps,lp.newtons
start=dict(lp.v); worst=0
B=[]
for k in range(1,N+1):
    lp.solve({"Rotor":2*math.pi*k/N}); worst=max(worst,max(lp.errors().values())); B.append(math.degrees(lp.v["Blade 1"]))
print('ms/frame',1000*(time.perf_counter()-t)/N, 'steps',lp.steps-s0,'newton blocks',lp.newtons-n0,'worst mm',worst*1000)
print('cycle end diff', {n:(lp.v[n]-start[n])-(2*math.pi if n in('Rotor','Ring turn') else 0) for n in lp.v})
print(min(B),max(B), lp.margin())
for w in ({"Tilt X":math.radians(60)},{"Height":0.3}):
    try: lp.solve(w); print('ok?',w,lp.margin())
    except Unreachable as e: print(e, {k:round(v,3) for k,v in lp.v.items()})
