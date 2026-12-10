import re, subprocess, json, datetime as dt, sys
S=__import__('os').environ.get('RAW', '/tmp/0584-raw')
R=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))))
def T(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00'))
rows=[l.rstrip('\n').split('|',3) for l in open(S+'/claims.txt')]
rows.reverse()
ev=[]
for h,a,c,s in rows:
    m=re.match(r'Version claim: (0\.2\.\d+) for task (\S+)',s)
    if m:
        txt=subprocess.run(['git','-C',R,'show',h+':tasks/MERGING.md'],capture_output=True,text=True).stdout
        line=[l for l in txt.splitlines() if l.startswith(m.group(1)+' ·')]
        br=line[0].split(' · ')[2] if line else '?'
        ev.append(('claim',T(c),m.group(1),m.group(2),br,'took over' in s)); continue
    m=re.match(r'Version claim: free again \(task (\S+), (0\.2\.\d+)\)',s)
    if m: ev.append(('free',T(c),m.group(2),m.group(1),None,False)); continue
    ev.append(('other',T(c),None,None,s,False))
json.dump([[e[0],e[1].isoformat(),*e[2:]] for e in ev],open(S+'/events.json','w'),indent=0)
for e in ev: print(e[0],e[1].strftime('%m-%d %H:%M'),*e[2:])
