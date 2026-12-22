"""Task 0830c: a click on the TOP of the loading arm wheel makes Draw cable route blame the tensioner.
cd <the tag's worktree>; ~/venv/bin/python <this> <Workboat.step> <out folder>"""
import sys
src=open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'control.py')).read().split("Y = 3700.0")[0]
exec(src)
print([[tuple(map(float,r[0])),tuple(map(float,r[1]))] for r,_ in lay.CLICKS])
parts={o.name:o for o in sc.objects}
def c(n):
    o=next(o for o in sc.objects if o.name.startswith(n)); b=[o.matrix_world@Vector(k) for k in o.bound_box]; return 1000*sum(b,Vector())/8,b
import itertools
def top(n,dx=0,dy=0):
    m,b=c(n); return ((m.x+dx,m.y+dy,9000.0),(0,0,-1.0))
g=[cast(*lay.CLICKS[0][0])]
coil=g[0][0]; 
def seq(names,sideways):
    out=[]
    for n in names:
        r=cast(*n); ob=r[0]; before=out[-1][1] if out else np.array(g[0][2])
        rr=drawn.tensioner_rollers(sc,ob,before,0.01)
        if rr: print("   tens ->",[(p.name,[round(1000*v) for v in q]) for p,q in rr]); out+=[(p,np.array(q),False) for p,q in rr]
        else: out.append((ob,np.array(r[2]),False))
    return out
fr=[o for o in sc.objects if o.name.startswith("PORTAL FRAME")]
def topo(o):
    b=[o.matrix_world@Vector(k) for k in o.bound_box]; m=1000*sum(b,Vector())/8; return ((m.x,m.y,9000.0),(0,0,-1.0))
dr=sorted([o for o in sc.objects if o.name.startswith("DECK ROLLER") and o.type=="MESH" and "Shaft" not in o.name],key=lambda o:-(o.matrix_world@Vector(o.bound_box[0])).x)
fr.sort(key=lambda o:-(o.matrix_world@Vector(o.bound_box[0])).x)
print([o.name for o in dr],[o.name for o in fr])
cl=[top("GUIDE SHEAVE"),top("INLET CHUTE")]+[topo(o) for o in fr]+[topo(o) for o in dr[:2]]
w=seq(cl,0); 
for d in (0.02,0.12):
    print("CHECK",d,paths.check_route(sc,drawn.spot(*g[0]),w,None,d))
    st=cast(*top("STERN CHUTE")); w2=w+[(st[0],np.array(st[2]),False)]
    print("CHECK+stern",d,paths.check_route(sc,drawn.spot(*g[0]),w2,None,d))
r0=cast(*lay.CLICKS[1][0]); w3=[(r0[0],np.array(r0[2]),False)]+w2[1:]
pass;print("CHECK lesson sheave click",paths.check_route(sc,drawn.spot(*g[0]),w3,None,0.02),"|",paths.check_route(sc,drawn.spot(*g[0]),w3,None,0.12))
