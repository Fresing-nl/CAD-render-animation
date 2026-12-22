"""s2.txt / s2l.txt / alone.txt of sim2.py and sim.py -> SERVER-TABLE.md"""
import re,sys
S=sys.argv[1]+'/'; R={}
for f in ('s2.txt','s2l.txt'):
    for l in open(S+f):
        if l.startswith('machine') or not l.strip(): continue
        a=l.split('|'); nm,n,k,x,y=a[0].rsplit(None,4); R[(nm.strip(),int(n),k)]=[(x,y),a[1].split(),a[2].split(),a[3].strip()]
order=['EPYC 16c','fast 16c (9950X)','EPYC 24c','EPYC 32c','EPYC 2x24c','EPYC 48c','EPYC 64c','EPYC 2x32c','EPYC 2x64c']
def t(x):
    x=float(x)
    return '–' if x!=x else '< 1 min' if x<1 else f'{x:.0f} min' if x<180 else f'{x/60:.0f} h'
def two(g,h): return '–' if t(g[0])=='–' else 'cannot keep up' if h>24 and float(g[0])>300 else f'{t(g[0])} · {t(g[1])}'
o='''# 0788 – what a server does with 20, 50 and 90 requests a day

A simulation, not a measurement on such a machine: three days of requests, spread over the hours as the runs of 11 – 21 Dec were;
each request = one real run of those days (its tests, their processor time on GitHub, what was really red). Speed of a core: from
the same tests on GitHub's EPYC 7763 against its other processors; the desktop kind from the owner's PC (131 pieces in 77 min).
**± 30 % until a day on a real machine** (the report's plan). More than 24 busy hours a day = it cannot keep up.

**A** = a full run only in the merge train, tasks get nothing · **B** = one full run a task, one more when red, + the train ·
**new** = every request is answered: only the tests that can have changed, likely red ones first, + a full run in the train.
"16c" = 16 cores; "2x32c" = two processors of 32. Two numbers = half of the requests within · 9 of 10 within.

| Machine | Requests a day | Way | Full answer | First real red | Train | Hours busy a day |
| --- | ---: | --- | --- | --- | --- | ---: |
'''
for nm in order:
    for n in (20,50,90):
        for k in ('A','B','new'):
            g=R[(nm,n,k)]; h=float(g[3]); o+=f"| {nm} | {n} | {k} | {two(g[0],h)} | {two(g[2],h)} | {two(g[1],h)} | {h:.1f} |\n"
o+='\n**One request on an idle machine** (minutes)\n\n| Machine | Full run | New way: half within | average | 9 of 10 within |\n| --- | ---: | ---: | ---: | ---: |\n'
for l in open(S+'alone.txt'):
    m=re.match(r"(.{18}) full +([\d.]+) .*median +([\d.]+) mean +([\d.]+) p90 +([\d.]+)",l)
    if m: o+=f"| {m[1].strip()} | {float(m[2]):.0f} | {float(m[3]):.0f} | {float(m[4]):.0f} | {float(m[5]):.0f} |\n"
o+='\n"64c low / high" = the same machine with the most hopeful and the most careful guess of its speed (the careful one follows a public benchmark).\n'
open(sys.argv[2],'w').write(o)
