import json,os,collections,statistics as st,re
from datetime import datetime as D
S='/tmp/claude-0/s/130333279597/scratchpad/'
runs=json.load(open(S+'runs.json'))
T=lambda s: D.fromisoformat(s.replace('Z','+00:00')) if s else None
def mode(run,js):
    n={}
    for j in js:
        if j['name'] not in n or j['run_attempt']>=n[j['name']]['run_attempt']: n[j['name']]=j
    v=next((x for x in n if x.startswith('Tests - verdict')),'')
    if 'lane run' in v: return 'lane'
    if 'catch-up' in v: return 'catchup'
    t=[j for j in n.values() if re.match(r'Linux - (test suite|real app)|Windows - install',j['name']) and j['conclusion'] not in('skipped',None)]
    if any(j['name'].startswith('Precheck') and j['conclusion']=='failure' for j in n.values()): return 'precheck-failed'
    if len(t)>40: return 'full'
    return 'other'
cnt=collections.Counter(); full=[]; step=collections.Counter(); jm=[]
for rid,r in runs.items():
    p=S+f'jobs/{rid}.json'
    if not os.path.exists(p): continue
    js=json.load(open(p)); m=mode(r,js); r['mode']=m
    red={j['name'] for j in js if j['conclusion'] in('failure','timed_out') and re.match(r'Linux - (test suite|real app)',j['name'])}
    cnt[(m,r['conclusion'],bool(red))]+=1
    if m=='full': full.append(rid)
json.dump(runs,open(S+'runs2.json','w'))
print(cnt); print('full',len(full))
F=[(runs[r]['created_at'],r) for r in full]; print(min(F),max(F))
tot=[]; per=collections.defaultdict(list)
for r in full:
    if runs[r]['conclusion']!='success': continue
    js=json.load(open(S+f'jobs/{r}.json')); s=0
    for j in js:
        if not j['started_at'] or not j['completed_at'] or j['conclusion']=='skipped' : continue
        d=(T(j['completed_at'])-T(j['started_at'])).total_seconds(); s+=d
        k='win' if j['name'].startswith('Windows') else 'suite' if 'test suite' in j['name'] else 'real' if 'real app' in j['name'] else 'other'
        per[k+'|TOTAL'].append((r,d))
        for n,c,a,b in j['steps']:
            if a and b: per[k+'|'+re.sub(r'\(piece.*','',n)[:60]].append((r,(T(b)-T(a)).total_seconds()))
    tot.append(s/60)
n=len(tot); print('green full',n,'job-min median',st.median(tot))
for k,v in sorted(per.items(),key=lambda x:-sum(d for _,d in x[1])):
    t=sum(d for _,d in v)/60/n
    if t>1: print(f'{t:7.1f} min/run  {k}')
