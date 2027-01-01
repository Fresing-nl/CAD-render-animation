"""Portal trim built against the same ring and end plane as the retaining wall."""
import math

import numpy as np

from .rail_work_mesh import tube


def front(d, x, sg, reach, top, lip):
    c = d.c
    style, w, h = c.mouth, c.half, c.crown

    def slab(distance, y, z, depth, width, height, mat="concrete", bevel=.025):
        d.box(x+sg*distance, y, z, depth, width, height, mat, bevel)

    def pilasters(width, thickness, mat):
        for k in (-1, 1):
            y = k*(reach-width/2)
            slab(.34,y,top/2,thickness,width,top,mat)
            slab(.38,y,.36,thickness+.12,width+.13,.72,"plinth")
            slab(.38,y,top-.24,thickness+.12,width+.13,.25,"coping")

    if style in ("ribs", "fluted", "deco", "blade"):
        width = .28 if style == "ribs" else .13
        pitch = {"ribs": .94, "fluted": .36, "deco": .54, "blade": 1.26}[style]
        mat = "steel" if style == "blade" else "coping"
        ys = np.arange(-reach+.25, reach-.2, pitch)
        height = max(.65, top-h-.24)
        slab(.28,0,top-.5*height,.16,2*reach,height,"tile" if style=="deco" else "panels")
        slab(.46,ys,top-height/2,.32,width,height+.2,mat)
        if style == "deco":
            for k in (0,1,2):
                slab(.36,0,top+.13+k*.24,.74,2*reach-1.6*k,.24,"masonry")
        if style == "blade":
            slab(.61,0,top,.97,2*reach+.5,.25,"blue")
        pilasters(.4,.55,mat)
    elif style in ("voussoirs", "keystone", "brick", "steps", "scallop"):
        mat = "brick" if style == "brick" else "stone1"
        pilasters(.38,.61,mat)
        if style == "steps":
            for k in range(3):
                slab(.23,0,top+.38+k*.5,.72,2*reach-2.5*k,.5,"masonry")
            for k in (-1, 1):
                slab(.27,k*(reach-.22),top+.66,.94,.86,1.4,"stone2")
        if style == "scallop":
            # Cast rendered parapet with a central rising curl and a light bead.
            y = np.linspace(-reach,reach,97)
            z = top+.28+1.84*np.cos(math.pi*y/(2*reach))**4+.23*np.cos(2.4*y)
            d.grid(np.stack([np.column_stack((np.full_like(y,x+sg*dx), y, high))
                             for dx, high in ((.22, np.full_like(y,h+.38)),(.45,z),(.05,z),(.05,np.full_like(y,top)))]), "stucco")
            q = np.column_stack((np.full_like(y,x+sg*.46),y,z))
            d.bars(q[:-1],q[1:],tube(.066),[1,0,0],"white")
        if style == "keystone":
            slab(.4,0,h+.25,.54,.88,.51,"coping")
        for k in (-1, 1):
            slab(.4,k*(w+.45),min(c.height, h)-.12,.62,.68,.26,"stone0")
    elif style in ("visor", "snow", "battered", "collar"):
        chain = []
        for amount, distance in ((.01,1.55),(.018,1.78),(.065,1.88),(.102,1.84),(.115,1.55)):
            p = lip.copy()
            p[:,1:] *= 1+amount
            if style == "collar":
                p[:,0] += sg*distance
            elif style == "visor":
                p[:,0] += sg*(distance+1.9*(p[:,2]/h)**2)
            else:
                p[:,0] += sg*(distance+.8-1.8*p[:,2]/h)
            chain.append(p)
        d.grid(np.stack(chain),"steel" if style=="collar" else "coping")
        # Carry the outer lip all the way back into the headwall.
        rear = chain[-1].copy()
        rear[:,0] = x
        d.grid(np.stack([rear,chain[-1]]),"concrete")
        if style == "snow":
            for k in (-1,1):
                slab(.57,k*(w+.46),h/2,.85,.39,h,"plinth")
    elif style in ("cornice", "fascia", "tram", "lintel"):
        for i in range(3 if style=="cornice" else 1):
            mat = {"fascia":"aqua","tram":"ochre","lintel":"blue"}.get(style,"coping")
            slab(.48+i*.09,0,h+.58+.22*i,.79,2*reach,.19,mat)
        if style == "tram":
            pilasters(.38,.38,"tile")
    elif style == "gable":
        pilasters(.36,.6,"masonry")
        for k in (-1,1):
            d.boxes([[x+sg*.51,k*reach/2,top+1.1]], [1.32,0,0],
                    [0,k*(reach/2+.4),-1.08],[0,0,.135],"timber",.025)
            for i in range(10):
                height = 1.99*(1-(i+.5)/10)
                slab(.29,k*reach*(i+.5)/10,top+.12+height/2,.37,reach/10-.02,height,"timber")
    elif style == "animal":
        for k in (-1,1):
            a = np.linspace(0,6,6)
            y = k*(w+.49+a*.35)
            z = top*(1-a/6)
            d.box(x+sg*a,y,z+.7,.065,.065,1.4,"steel")
            for dz in np.arange(.15,1.4,.18):
                q = np.column_stack((x+sg*a,y,z+dz))
                d.bars(q[:-1],q[1:],tube(.013,6),[0,0,1],"steel")
    if d.near and c.use in ("road","rail"):
        # Cast lift lines and vertical runoff below the cap.
        for k in (-1,1):
            y = k*(reach-.21)
            slab(.23,y,np.arange(.69, top, .69),.022,.4,.018,"joint",0)
        if top > h+.85:
            for y in d.rng.uniform(-reach+.2,reach-.2,13):
                length = d.rng.uniform(.18,min(1.34,top-h-.4))
                p = np.linspace(0,1,7)
                d.grid(np.stack([np.column_stack((np.full_like(p,x+sg*.225),
                       y+.026*np.sin(8*p)+k*.073*(1-p*.95)*d.rng.uniform(.46,1.15,len(p)),top+.025-p*length)) for k in (-1,1)]),"runoff")
