import ast,glob,re,json
# a speed check: an assert (or `if … raise`/check()) comparing something derived from a clock with a number
CL=re.compile(r'\b(perf_counter|process_time|thread_time|monotonic|time\.time|steady\.(best|since|scaled|own_cpu|start|yard)|timeit)\b')
out={}
for p in sorted(glob.glob('tests/*.py')+glob.glob('tools/ui_test_*.py')):
    t=open(p).read()
    if not CL.search(t): continue
    tree=ast.parse(t); src=t.split('\n'); hits=[]
    for f in ast.walk(tree):
        if not isinstance(f,(ast.FunctionDef,)): continue
        seg='\n'.join(src[f.lineno-1:f.end_lineno])
        if not CL.search(seg): continue
        timed=set(re.findall(r'(\w+)\s*(?:,\s*\w+\s*)?=\s*[^=\n]*(?:perf_counter|process_time|thread_time|monotonic|time\.time|steady\.)',seg))
        for n in ast.walk(f):
            if isinstance(n,ast.Compare) and any(isinstance(o,(ast.Lt,ast.LtE)) for o in n.ops):
                s=ast.get_source_segment(t,n) or ''
                names={x.id for x in ast.walk(n) if isinstance(x,ast.Name)}
                if (CL.search(s) or names&(timed-{'t0','t1','t','now','start','end','deadline'})) :
                    hits.append((f.name,n.lineno,s[:90],'steady' if 'steady' in seg else 'clock'))
    if hits: out[p]=hits
n=0
for p,h in out.items():
    fs=sorted({(a,d) for a,_,_,d in h}); n+=len(fs)
    print(p,len(fs),[f'{a}:{d}' for a,d in fs][:4], '|',h[0][2])
print(len(out),'files',n,'functions')
json.dump(out,open('/tmp/claude-0/s/130333279597/scratchpad/speed.json','w'))
