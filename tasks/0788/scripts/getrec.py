import json,subprocess,sys,os,pickle,re,collections
sys.path.insert(0,'/home/user/CAD-render-animation/tools/testsel'); import collect
from concurrent.futures import ThreadPoolExecutor
S='/tmp/claude-0/s/130333279597/scratchpad/'; rid=sys.argv[1]; d=S+f'rec{rid}/'; os.makedirs(d,exist_ok=True)
R='repos/Fresing-nl/CAD-render-animation/actions/'
def gh(p): return subprocess.run(['gh','api',p],capture_output=True,text=True,errors='replace').stdout
js=[]
for p in range(1,5):
    b=json.loads(gh(R+f'runs/{rid}/jobs?per_page=50&page={p}'))['jobs']; js+=b
    if len(b)<50: break
def log(j):
    f=d+f"{j['id']}.txt"
    if not os.path.exists(f):
        t=gh(R+f"jobs/{j['id']}/logs"); 
        if t: open(f,'w').write('\n'.join(l[29:] for l in t.split('\n')))
    return j,open(f).read() if os.path.exists(f) else ''
L=[j for j in js if j['name'].startswith('Linux') and j['conclusion'] in('success','failure')]
rec={};secs=collections.defaultdict(list);piece={}
with ThreadPoolExecutor(16) as ex:
    for j,t in ex.map(log,L):
        r=collect.read(t)
        if not r: print('no record:',j['name'],j['conclusion'],len(t))
        for u in r:
            if u[:2] in('P:','R:'): piece[u]=j['name']
        collect.merge(rec,r)
        for m in re.finditer(r'^FREACH (\S+) (ok|FAILED|code \S+) ([\d.]+)(?: ([\d.]+))?(?: (\S*))?$',t,re.M):
            u=m[1] if m[1].startswith('R:') else 'T:'+m[1]
            secs[u].append((j['name'],m[2],float(m[3]),float(m[4] or 0),m[5] or ''))
            if m[2]!='ok': print('NOT OK',j['name'],m[0][:90])
        m=re.search(r'PCC_LINE_SECS linux (\{.*\})',t)
pickle.dump(dict(rec=rec,secs=dict(secs),piece=piece),open(S+f'rec{rid}.pkl','wb'))
print(len(L),'jobs',collections.Counter(u[:2] for u in rec),'timed',len(secs))
