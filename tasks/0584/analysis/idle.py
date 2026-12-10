import json, glob, datetime as dt, statistics as st
S=__import__('os').environ.get('RAW', '/tmp/0584-raw')
def T(s): return dt.datetime.fromisoformat(str(s).replace('Z','+00:00'))
runs=[]
for f in glob.glob(S+'/runs_*.json'): runs+=json.load(open(f))['workflow_runs']
runs=[r for r in runs if r['name']=='Tests']
seen=set(); runs=[r for r in runs if not (r['id'] in seen or seen.add(r['id']))]
M=json.load(open(S+'/merges.json'))
ev=json.load(open(S+'/events.json'))
# claim timeline
hold=[]; cur=None
for k,t,*_ in ev:
    t=T(t)
    if k=='claim' or (k=='other' and 'no version for' in str(_[2] or '')):
        if cur is None: cur=t
    elif k=='free' or (k=='other' and 'free again' in str(_[2] or '')):
        if cur: hold.append((cur,t)); cur=None
W0=T('2026-12-05T00:00:00+00:00'); W1=T('2026-12-09T15:00:00+00:00')  # 111 h window
# first green full run (non-lane) per branch before its claim
import sys, os
def isfull(i):
    f=f'{S}/jobs/{i}.json'
    if not os.path.exists(f): return False
    J=json.load(open(f))['jobs']
    v=[j['name'] for j in J if 'verdict' in j['name']]
    return bool(v) and 'lane' not in v[0] and 'helper' not in v[0]
rows=[]
for m in M:
    if 'free' not in m: continue
    cl=T(m['claim'])
    g=[r for r in runs if r['head_branch']==m['br'] and r['conclusion']=='success' and T(r['updated_at'])<cl and isfull(r['id'])]
    if not g: continue
    g=max(g,key=lambda r:T(r['updated_at']))
    rows.append(dict(ver=m['ver'],task=m['task'],br=m['br'],green=T(g['updated_at']),claim=cl,wait=(cl-T(g['updated_at'])).total_seconds()/60,title=g['display_title'][:60]))
uniq={}
for r in rows:
    uniq.setdefault(r['task'],r)
rows=sorted(uniq.values(),key=lambda r:r['claim'])
w=[r['wait'] for r in rows]
print('n',len(w),'green->claim median %.0f p75 %.0f max %.0f sum %.0f h'%(st.median(w),sorted(w)[3*len(w)//4],max(w),sum(w)/60))
# minute-by-minute: claim free AND someone green waiting
t=W0; free=0; free_wait=0; free_nowait=0; queue_len=[]
while t<W1:
    held=any(a<=t<b for a,b in hold)
    waiting=[r for r in rows if r['green']<=t<r['claim']]
    if not held:
        free+=1
        if waiting: free_wait+=1
        else: free_nowait+=1
    queue_len.append(len(waiting))
    t+=dt.timedelta(minutes=1)
print('window min',int((W1-W0).total_seconds()/60),'free',free,'free while a green task waited',free_wait,'free, nobody green',free_nowait)
print('waiting queue: median %d max %d mean %.1f'%(st.median(queue_len),max(queue_len),sum(queue_len)/len(queue_len)))
# gaps
gaps=[(hold[i][1],hold[i+1][0]) for i in range(len(hold)-1)]
gaps=[(a,b) for a,b in gaps if (b-a).total_seconds()>=30*60]
for a,b in gaps:
    wt=[r['task'] for r in rows if r['green']<=a and r['claim']>=b]
    nxt=[r for r in rows if r['claim']>=b][:1]
    import sys
    print(a.strftime('%d %H:%M'),'->',b.strftime('%d %H:%M'),'%4.0f min'%((b-a).total_seconds()/60),'green waiting at start:',wt,'next:',nxt[0]['task'] if nxt else '', 'its green %s'%nxt[0]['green'].strftime('%d %H:%M') if nxt else '')
json.dump([dict(r,green=str(r['green']),claim=str(r['claim'])) for r in rows],open(S+'/green_wait.json','w'),indent=1)
