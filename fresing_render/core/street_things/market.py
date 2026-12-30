"""Small traders. The long counter is on the -Y side."""
import math

from .fittings import DARK, GOLD, RED, SIDES, WHITE, foot, hinges, letters, street


def produce(d,x,y,z,i):
    with d.at((x,y,z),rx=9):
        d.box("wood#b9996c",(.531,.426,.018))
        for s in SIDES:
            d.box("wood#c4a679",(.018,.418,.133),(.256*s,0,.065))
            for h in (.034,.10):
                d.box("wood#b3925e",(.528,.013,.052),(0,.207*s,h))
                for t in SIDES:
                    d.bolt("steel",(.253*t,.214*s,h),.003,out="y" if s>0 else "-y")
        if not d.far:
            for j in range(5):
                for k in range(4):
                    colour = ("#bc3921","#8eae42","#f89423","#774632")[i%4]
                    xx = .094*(j-2)+d.a.rnd.uniform(-.005,.005)
                    yy = .092*(k-1.5)
                    d.ball("plastic"+colour,.047,(xx,yy,.061),n=d.n(14,7),squash=.91+i*.046)
                    if d.close:
                        d.stick("wood#704632",(xx,yy,.098),(xx+.004,yy,.116),.002)
        else:
            d.box((RED,GOLD)[i%2],(.486,.37,.09),(0,0,.059))


def cover(d,style):
    # The edge loops keep the awning tied at the corners. Each bay sags in two directions.
    def cloth(x,y):
        z = 2.26+{"ridge":.42*(1-abs(y/.9)),"lean":.19*(y+.9),"flat":0}[style]
        return z-.081*(1-(x/1.4)**2)-.024*(1-(y/.9)**2)

    for s in SIDES:
        d.stick("alu",(-1.39,s*.878,cloth(-1.39,s*.878)),(1.39,s*.878,cloth(1.39,s*.878)),.019)
        for t in SIDES:
            x,y = s*1.32,t*.812
            foot(d,x,y,.113)
            d.stick("zinc",(x,y,0),(x,y,cloth(x,y)),.021)
            d.stick("zinc",(x,y,1.768),(.874*s,y,cloth(.874*s,y)),.015)
            d.tube("canvas#94734e",[(x,y,2.027),(x+.046*s,y+.047*t,2.135),(1.386*s,.89*t,cloth(1.39,.89*t)),
                                   (x-.019*s,y,2.086),(x,y,2.027)],.005,spline=2)
            d.bolt("steel",(x,y-.021,1.768),.009,out="-y")
        for t in SIDES:
            d.stick("alu",(1.32*s,.89*t,cloth(1.32,.89*t)),(1.32*s,0,cloth(1.32,0)),.019)
    for i in range(12):
        look = "canvas" if i%2 else "canvas#f1e7d2"
        n,m = d.n(7,4,2),d.n(16,6,2)
        xs = [(i+j/n)*2.8/12-1.4 for j in range(n+1)]
        ys = [j*1.8/m-.9 for j in range(m+1)]
        d.grid(look,[[(x,y,cloth(x,y)+.015) for y in ys] for x in xs],thick=.004)
        for s in SIDES:
            d.grid(look,[[(x,s*(.9+.017*t*math.sin(37*x)),cloth(x,.9*s)+.015-t*(.132+.041*math.sin(math.pi*j/n)))
                          for t in (1,0)] for j,x in enumerate(xs)],thick=.004)
        if d.close:
            d.tube("cloth#bca77d",[(xs[0],y,cloth(xs[0],y)+.016) for y in ys],.002)


def stall(d,a):
    cover(d,a["style"])
    for s in SIDES:
        for t in SIDES:
            d.stick_square("wood#926637",(s*1.113,-.405+.236*t,0),(.953*s,-.405+.215*t,.841),.069)
        d.box("wood#8e653c",(.081,.62,.072),(1.02*s,-.414,.81))
    d.box("wood#b4905a",(2.52,.69,.057),(0,-.402,.87))
    n = d.n(144,48,8)
    d.grid("cloth",[[(x,-.753-.027*math.sin(23*x)*t,.896-.694*t+.052*t*math.cos(6*x)) for t in (1,.45,0)]
                    for x in (2.513*(i/n-.5) for i in range(n+1))],thick=.003)
    for i in range(4):
        produce(d,(i-1.5)*.599,-.405,.94,i)


def kiosk(d,a):
    d.stand("concrete",(2.442,1.891,.126))
    for s in SIDES:
        d.stand("painted",(.088,1.846,2.245),(s*1.181,0,.121))
        d.stand("painted",(.418,.105,2.25),(s*.987,-.886,.121))
        for y in (-.915,.915):
            d.stand("paint",(.107,.107,2.32),(s*1.186,y,.092))
            foot(d,s*1.186,y,.148)
    d.stand("painted",(2.385,.066,2.246),(0,.893,.12))
    d.box("painted",(1.601,.091,.841),(0,-.897,.538))
    d.box("paint",(2.452,.106,.477),(0,-.898,2.126))
    letters(d,"ZOVI",0,-.955,2.144,.203,WHITE)
    d.box("wood#836344",(1.772,.452,.057),(0,-.984,.953))
    d.box("steel",(2.59,2.065,.104),(0,0,2.38))
    if a["style"]=="gable":
        for s in SIDES:
            d.box("paint", (2.60,1.128,.084),(0,s*.508,2.635),rx=-s*23)
            d.plate("painted",[(-1.019,0),(1.019,0),(0,.424)],.05,(1.18*s,0,2.415),"side")
    elif a["style"]=="closed":
        for i in range(23):
            d.box("alu",(1.57,.036,.038),(0,-.897,.999+i*.04))
        d.box("rubber",(.18,.044,.027),(0,-.934,1.12))
    else:
        d.box("paint",(2.569,2.032,.094),(0,0,2.469))
    for i in range(15):
        d.box("wood#936d47",(.095,.026,.754),((i-7)*.103,-.951,.536))
    # Staff door at the back. Its clear area is distinct from the customer's.
    d.box("paint",(.862,.039,2.073),(0,.94,1.165))
    hinges(d,-.422,.971,1.16,2.01,.018)
    d.bolt("chrome",(.349,.963,1.223),.026,out="y")
    if a["style"]!="closed":
        d.box("paint", (1.603,.805,.045),(0,-1.323,1.893),rx=-8)
        for s in SIDES:
            d.stick("steel",(.744*s,-.93,1.305),(.744*s,-1.637,1.931),.014)
            d.stick("zinc",(.604*s,-.933,1.844),(.767*s,-.933,1.844),.026)
        for z in (1.02,1.42,1.82):
            d.box("wood#ba8d5c",(2.338,.314,.043),(0,.674,z))
            if not d.far:
                for i in range(12):
                    d.box((GOLD,WHITE,RED,DARK)[i%4],(.122,.142,.155+.04*(i%3)),((i-5.5)*.151,.609,z+.10+.02*(i%3)))
        d.box(DARK,(.22,.169,.13),(.627,-.894,1.045))
        d.box("glass",(.184,.035,.109),(.627,-.94,1.131),rx=-17)


def kiosk_size(a):
    closed = a["style"]=="closed"
    return {**a,"size":(2.6,2.45 if closed else 3.49,{"gable":2.90,"closed":2.43,"flat":2.52}[a["style"]])}


def access(a):
    from ..garden_things.base import oblong
    return [oblong(1.96,1.15,0,-1.786), oblong(1.04,1,0,1.507)]


THINGS = (
    street("kiosk",kiosk,(2.6,3.49,2.52),"flat gable closed","teal dark_green red",group="large",
           fits=kiosk_size,free=access,door=lambda a:(0,.962,.862)),
    street("market_stall",stall,(2.8,1.86,2.68),"ridge lean flat","red blue dark_green",1.17,group="large",
           tall=lambda a:{"ridge":2.68,"lean":2.62,"flat":2.28}[a["style"]]),
)
