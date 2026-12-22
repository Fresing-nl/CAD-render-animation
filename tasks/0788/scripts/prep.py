import json,pickle,sys,collections,os,time,re
sys.path.insert(0,'/home/user/CAD-render-animation/tools/testsel'); import pick
import numpy as np
S='/tmp/claude-0/s/130333279597/scratchpad/'
rid=sys.argv[1]
runs=json.load(open(S+'runs2.json')); trees=pickle.load(open(S+'trees.pkl','rb')); blobs=pickle.load(open(S+'blobs3.pkl','rb'))
R=pickle.load(open(S+f'rec{rid}.pkl','rb')); refsha=open(S+'refsha.txt').read().strip()
raw=lambda d:{p:x for p,x in d.items()}
def st(sha): return pick.State(trees[sha],blobs.get)
ref=st(refsha)
SKIPF={'tests/conftest.py'}
dep={}
for u,r in R['rec'].items():
    if u=='-': continue
    dep[u]=pick.clean(r,ref)
# the PC check / tour: a line can use what an earlier line of the same Blender made -> the piece's union, incl. its start
pieces=collections.defaultdict(list)
def uni(us):
    m={};w=set();d=set();g=False;sn=set();fi=set()
    for u in us:
        for f,x in dep[u]['mods'].items(): m.setdefault(f,set()).update(x)
        w|=dep[u]['whole'];d|=dep[u]['dirs'];g|=dep[u]['git'];sn|=dep[u]['seen'];fi|=dep[u]['find']
    return dict(mods=m,whole=w,dirs=d,git=g,seen=sn-w,find=fi-d)
imp={}
for u in dep:
    for f,x in dep[u]['mods'].items():
        if f.startswith('fresing_render/importer/'): imp.setdefault(f,set()).update(x)
units={}; cpu={}
for u in dep:
    if u.startswith('T:'): units[u]=dep[u]; cpu[u]=sum(x[3] or x[2]*1.6 for x in R['secs'].get(u,[]))
for u,rows in R['secs'].items():
    if not u.startswith('R:'): continue
    for job,ok,secs,c,ids in rows:
        k=u.split('#')[0]
        if ids:
            ids=ids.split(','); us=['P:'+i for i in ids if 'P:'+i in dep]+[x for x in (k+'/start',) if x in dep]
            name='Q:'+job+u[2:]; units[name]=uni(us); units[name]['ids']=set('P:'+i for i in ids)
        elif u in dep: name=u; units[u]=uni([u])
        else: print('no dep',u); continue
        for f,x in imp.items(): units[name]['mods'].setdefault(f,set()).update(x)
        cpu[name]=c or secs*1.9
print(len(units),'units, cpu h',round(sum(cpu.values())/3600,1), {k:round(sum(c for u,c in cpu.items() if u[0]==k)/3600,1) for k in 'TRQ'})

from multiprocessing import Pool
import subprocess,prints
def refof(x,c={}):
    if x not in c:
        try: c[x]=prints.pieces(subprocess.run(['git','cat-file','blob',x],capture_output=True,cwd='/home/user/CAD-render-animation').stdout.decode())
        except Exception: c[x]=({'*':x},{},{})
    return c[x]
if __name__=='__main__':
    start=pick.start_code(units.values()); print('start code',len(start),'functions')
    G=pick.Graph(pick.State(trees[refsha],refof))
    for f in trees[refsha]:
        if f.endswith('.py'):
            for p in G.s.of(f)[0]: G.targets(f,p)
    G.names(); TAB={}
    for f in trees[refsha]:
        if f.endswith('.py'):
            for p in G.s.of(f)[0]: TAB[(f,p)]=len(TAB)
    print('graph',flush=True)
    global_=(G,start)
def w(a):
    u,l=a; x=pick.used(units[u],G,l!='refs',start if l=='own' else frozenset())
    return u,l,(np.array([TAB[k] for k in x[0]],np.int32),np.array([TAB[k] for k in x[1] if k in TAB],np.int32),[y for y in x[2] if '.' in y])
if __name__=='__main__':
    import gc; gc.freeze()
    out={l:{} for l in (sys.argv[2].split(',') if len(sys.argv)>2 else ('refs','decl','own'))}
    with Pool(4) as p:
        for u,l,x in p.imap_unordered(w,[(u,l) for l in out for u in units],chunksize=16): out[l][u]=x
    import statistics
    for l in out: print(l,'median pieces',statistics.median(len(x[0]) for x in out[l].values()))
    pickle.dump(dict(units=units,cpu=cpu,use=out,start=start,tab=list(TAB)),open(S+f'prep{rid}'+('-'+sys.argv[2] if len(sys.argv)>2 else '')+'.pkl','wb')); print('prep ok')
