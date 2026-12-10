import json, datetime as dt, statistics as st, collections
S=__import__('os').environ.get('RAW', '/tmp/0584-raw')
def T(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00')) if s else None
R=json.load(open(S+'/segments.json'))
agg=collections.defaultdict(list); crit=collections.Counter(); njobs=[]; waits=[]; pre=[]; ex=[]
for r in R:
    J=json.load(open(f"{S}/jobs/{r['cu_id']}.json"))['jobs']
    J=[j for j in J if j['started_at'] and j['completed_at'] and j['conclusion'] not in ('skipped',)]
    run_start=min(T(j['created_at']) for j in J)
    run_end=max(T(j['completed_at']) for j in J)
    real=[j for j in J if (T(j['completed_at'])-T(j['started_at'])).total_seconds()>30]
    njobs.append(len(real))
    last=max(J,key=lambda j:T(j['completed_at']))
    crit[last['name'].split(' (')[0][:40]]+=1
    p=[j for j in J if j['name'].lower().startswith('precheck')]
    if p: pre.append((T(p[0]['completed_at'])-T(p[0]['created_at'])).total_seconds()/60)
    for j in real:
        w=(T(j['started_at'])-T(j['created_at'])).total_seconds()/60
        d=(T(j['completed_at'])-T(j['started_at'])).total_seconds()/60
        agg[j['name'].split(' (')[0][:45]].append((w,d)); waits.append(w)
    # slowest job execution
    ex.append(max((T(j['completed_at'])-T(j['started_at'])).total_seconds()/60 for j in real))
    r['crit']=last['name']; r['crit_d']=(T(last['completed_at'])-T(last['started_at'])).total_seconds()/60
    r['crit_wait']=(T(last['started_at'])-T(last['created_at'])).total_seconds()/60
print('jobs per catch-up: median',st.median(njobs),'min',min(njobs),'max',max(njobs))
print('precheck (created->done) median %.1f'%st.median(pre))
print('job wait for runner: median %.1f p90 %.1f max %.1f'%(st.median(waits),sorted(waits)[int(.9*len(waits))],max(waits)))
print('slowest job execution per run: median %.1f p25 %.1f p75 %.1f'%(st.median(ex),sorted(ex)[len(ex)//4],sorted(ex)[3*len(ex)//4]))
print('critical (last job) counts:',crit.most_common(8))
print('crit job wait median %.1f, exec median %.1f'%(st.median(r['crit_wait'] for r in R),st.median(r['crit_d'] for r in R)))
for k,v in sorted(agg.items(),key=lambda x:-st.median(d for w,d in x[1]))[:25]:
    print(f"{k:45s} n{len(v):3d} wait {st.median(w for w,d in v):4.1f} exec {st.median(d for w,d in v):5.1f} max {max(d for w,d in v):5.1f}")
json.dump(R,open(S+'/segments.json','w'),indent=1)
