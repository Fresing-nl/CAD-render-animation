import sys,os,time,signal,subprocess,struct,numpy as np; sys.path[:0]=['dev','dev/grains']; import client, tools_shapes as TS
from multiprocessing import shared_memory
PY=os.path.abspath('nv/bin/python'); v,t=TS.plough()
ok=lambda n,c,x='': print(('OK  ' if c else 'FAIL'),n,x,flush=True)
def mk(world='w',seed=0,c=None,kind=0):
    c=c or client.Client(PY,'cpu','api.log'); 
    if not c.blocks: ok('hello',c.ask('hello',api=1,app='t')['ok'])
    nx=ny=60; A,a=c.arrays(ground=((ny,nx),'f4')); A['ground'][:]=0
    S=[c.arrays(points=((20000,3),'f4'),speed=((20000,3),'f4'),top=((ny,nx),'f4'),out=((ny,nx),'f4')) for _ in range(3)]
    r=c.ask('open',world=world,solver='sand',settings=dict(cell=.025,box=[nx,ny],corner=[-30,-30],depth=.6,lump=.075,kind=kind),arrays=a,slots=[s[1] for s in S]); assert r['ok'],r
    c.ask('body',world=world,body='p',mesh=dict(points=(v*.5).tolist(),faces=t.tolist())); return c,S
def run(c,k,world='w',mode='bake',**kw): return c.ask('run',world=world,mode=mode,frame=k,dt=.04,steps=1,places={'p':[-.3+.02*k,0,max(0,.5-.05*k),0,0,0,1]},slot=k%3,**kw)
c,S=mk()
for k in range(12): r=run(c,k)
ok('run',r['ok'],r); a=S[2][0]['points'][:r['count']].copy(); c.ask('keep',world='w',mark='m')
for k in range(12,18): r=run(c,k)
b=S[2][0]['points'][:r['count']].copy(); ok('back',c.ask('back',world='w',mark='m')['ok'])
for k in range(12,18): r=run(c,k)
d=np.abs(S[2][0]['points'][:r['count']]-b).max(); ok('keep / back gives the same',d==0,'worst %.3g m'%d)
ok('jump',run(c,30,jump=True)['ok']); ok('top finite',np.isfinite(S[0][0]['top']).all())
for name,kw in (('closed world',dict(do='run',world='x',mode='bake',frame=0,dt=.04,places={},slot=0)),('missing field',dict(do='run',world='w')),('array outside',dict(do='open',world='z',solver='sand',settings={},arrays={'ground':{'block':c.blocks[0].name,'offset':0,'dtype':'f4','shape':[9999,999]}},slots=[])),('wrong api',dict(do='hello',api=9))):
    r=c.ask(**kw); ok('refused: '+name,not r['ok'] and r['error']!='unknown',(r['error'],r['text'][:60]))
c2,S2=mk('q',c=c,kind=4); r=run(c,0,'q'); ok('two worlds in one helper',r['ok'] and set(c.ask('ping')['worlds'])=={'w','q'})
r=run(c,0,'w',mode='live'); ok('live says not exact',r['ok'] and r['exact'] is False)
c.post('ping'); c.p.stdin.write(b'JUNKJUNKJUNK'); c.p.stdin.flush(); time.sleep(1.5); ok('rubbish on the line ends it',c.p.poll() is not None)
names=[s.name for s in c.blocks]; c.close(); left=[n for n in names if os.path.exists('/dev/shm/'+n)]; ok('no shared memory left',not left,left)
# a second program, same path: the same numbers
c,S=mk(); 
for k in range(12): r=run(c,k)
d=np.abs(S[2][0]['points'][:r['count']]-a).max(); ok('another run of the program: the same',d==0,'worst %.3g m'%d)
c.post('run',world='w',mode='live',frame=1,dt=.04,steps=1,places={'p':[0,0,0,0,0,0,1]},slot=0); os.kill(c.p.pid,signal.SIGKILL); t0=time.time()
try:
    while time.time()-t0<5: c.poll(.5)
    ok('killed: noticed',False)
except client.Gone: ok('killed: noticed',True,'after %.2f s'%(time.time()-t0))
names=[s.name for s in c.blocks]; c.close(); ok('memory gone after a crash',not [n for n in names if os.path.exists('/dev/shm/'+n)])
t0=time.time(); c,S=mk(); r=run(c,0); ok('started again',r['ok'],'%.1f s until the first picture'%(time.time()-t0)); c.close()
# the app dies: the helper goes
q=subprocess.Popen([sys.executable,'-c',"import sys,time;sys.path[:0]=['dev/grains'];import client;c=client.Client(%r,'cpu','api.log');c.ask('hello',api=1);print(c.p.pid,flush=True);time.sleep(60)"%PY],stdout=subprocess.PIPE,text=True); pid=int(q.stdout.readline()); q.kill(); q.wait(); time.sleep(2.5)
st=open('/proc/%d/stat'%pid).read().split()[2] if os.path.exists('/proc/%d'%pid) else 'gone'; ok('the app dies, the helper ends',st in('gone','Z'),st)
