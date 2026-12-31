"""Stepped piers, weatherings and a ramping arch above the aisle. +x points to the nave."""
from .church_windows import STONE


def pier(m, h, wall, level, reach=0):
    width = min(.55,h*.048)
    for i, (a,b) in enumerate(((0,.44),(.44,.77),(.77,1))):
        x = -(1.85-.37*i)*width
        r = width*(1-.09*i)
        m.box(x,0,-r,r,a*h,b*h-.14,wall)
        # Sloped cap sheds rain outwards.
        profile = [(x-.04,b*h-.15),(.02,b*h-.15),(.02,b*h+.15),(x-.04,b*h-.04)]
        m.slab(profile,-r-.055,r+.055,STONE,back=True)
    if not reach:
        return
    for i in range(10 if level==2 else 4):
        n = 10 if level==2 else 4
        def arch(t):
            return reach*t,h*(.78+.55*(1-(1-t)**2)**.5)
        a,b = arch(i/n)
        c,d = arch((i+1)/n)
        m.slab([(a,b),(c,d),(c,d+width),(a,b+width)],-width*.53,width*.53,STONE,back=True)
    m.lathe([(width,h),(width*.85,h+.55),(0,h+width*5)],STONE,(-width*.45,0),4,False)
