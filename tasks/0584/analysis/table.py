import json, datetime as dt, glob, statistics as st, re, csv
S=__import__('os').environ.get('RAW', '/tmp/0584-raw')
def T(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00')) if s else None
ev=json.load(open(S+'/events.json'))
runs=[]
for f in sorted(glob.glob(S+'/runs_*.json')): runs+=json.load(open(f))['workflow_runs']
tests=[r for r in runs if r['name']=='Tests']
rel={}
for l in open(S+'/releases.tsv'):
    p=l.rstrip('\n').split('\t')
    rel[p[0]]=(T(p[1]),T(p[2]))
# pair claims and frees
merges=[];cur=None
for kind,t,ver,task,br,took in ev:
    t=T(t)
    if kind=='claim':
        if cur and not took and cur.get('free') is None: cur['note']='replaced'
        if cur and took: cur['lost']=t; cur['lostto']=task
        cur=dict(ver=ver,task=task,br=br,claim=t,took=took); merges.append(cur)
    elif kind=='free':
        m=[x for x in merges if x['ver']==ver and x['task']==task]
        if m: m[-1]['free']=t
    elif kind=='other':
        if 'no version for' in ver if ver else False: pass
out=[]
for m in merges:
    if 'free' not in m: continue
    v='v'+m['ver']
    br=[r for r in tests if r['head_branch']==m['br'] and T(r['created_at'])>=m['claim']-dt.timedelta(minutes=2) and T(r['created_at'])<=m['free']]
    mr=[r for r in tests if r['head_branch']=='main' and r['event']=='push' and T(r['created_at'])>=m['claim'] and T(r['created_at'])<=m['free']+dt.timedelta(minutes=5)]
    m['branch_runs']=[(r['id'],r['created_at'],r['run_started_at'],r['updated_at'],r['conclusion'],r['display_title'][:50]) for r in br]
    m['main_runs']=[(r['id'],r['created_at'],r['run_started_at'],r['updated_at'],r['conclusion']) for r in mr]
    m['rel']=rel.get(v)
    out.append(m)
json.dump(out,open(S+'/merges.json','w'),default=str,indent=1)
for m in out:
    hold=(m['free']-m['claim']).total_seconds()/60
    print(m['ver'],m['task'],f"{hold:5.0f}m", 'took' if m['took'] else '', len(m['branch_runs']),'br', len(m['main_runs']),'main', 'rel' if m['rel'] else 'NOREL')
