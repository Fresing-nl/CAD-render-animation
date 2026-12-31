"""1035l. Places of worship, with 1018c face tags. For the map handoff see tasks/1035/l-API.md."""
import math
import random


from . import building as B
from . import building_shape as S
from .building_pieces import STEP, WHAT, Mesh, outline as arch, buttress, domes, tower_tops
from .building_pieces.church_windows import GOLD, STONE, WOOD, bay, glaze, rose
from .building_pieces.looks import choice
from .building_styles.worship import TYPES, choose

MOSQUES = {"mosque", "cascade", "egypt", "maghreb"}
EAST = {"hall", "pagoda", "hindu"}
WHITE = choice("beam","timber white")
RED = choice("beam","timber red")


def _gable(m, w, d, z, rise, wall, roof, over=.18):
    a = w/2
    for y,dx in ((0,1),(d,-1)):
        m.face([(-a*dx,y,z),(a*dx,y,z),(0,y,z+rise)],wall)
    for s in (-1,1):
        m.slab([(0,z+rise),(s*(a+over),z-over*rise/a),(s*(a+over),z-over*rise/a+.16),
                (0,z+rise+.16)][::s],-over,d+over,roof,back=True)
    m.tube([(0,-over,z+rise+.16),(0,d+over,z+rise+.16)],.105,roof,8,caps=(True,True))


def _front(m, kind, w, z, wall, roof, level):
    a = w*.5
    if kind == "baroque":
        for i in (-1,1):
            for f in (.38,.52,.86):
                x = i*a*f
                h = z*(.96 if f<.8 else .59)
                m.box(x-.36,x+.36,-.45,0,0,h,STONE)
                for t in (0,h-.36):
                    m.box(x-.49,x+.49,-.53,0,t,t+.36,STONE)
            points = [(a*.51*i,-.42,z*.92),(a*.66*i,-.42,z*.69),(a*.87*i,-.42,z*.62)]
            m.tube(points,.17,STONE,8)
        m.box(-a,a,-.57,0,z*.57,z*.61,STONE)
        m.box(-a*.64,a*.64,-.58,0,z*.95,z,STONE)
        m.slab([(-.64*a,z),(.64*a,z),(0,z*1.17)],-.48,0,STONE,back=True)
        for i in (-1,1):
            m.tube([(i*a*.66,-.52,z),(0,-.52,z*1.18)],.19,STONE,6)
    if kind == "steeple":
        for f in (-.79,-.32,.32,.79):
            x = f*a
            m.lathe([(.42,0),(.42,.35),(.31,.42),(.25,z*.78),(.48,z*.82)],WHITE,(x,-1.7),12)
        m.box(-a,a,-2.36,0,z*.82,z*.89,WHITE)
        q = Mesh(m.tag)
        _gable(q,w,2.38,z*.89,w*.17,wall,roof)
        m.add(q,(0,-2.38,0))
    if kind == "synagogue":
        for j in range(1,10):
            t = z*j/10
            if t < 4 or t > z*.5:
                for s in (-1,1):
                    m.box(min(s*a,s*.31*a),max(s*a,s*.31*a),-.06,0,t,t+.17,choice("wall","brick brown"))
    if kind in ("baroque","cathedral","synagogue") and level:
        rose(m,0,z*(.78 if kind=="baroque" else .62),min(z*.145,w*.175),level==2)
    if kind == "concrete":
        for i in (-1,1):
            m.box(a*i-.23,a*i+.23,-1.32,0,0,z*1.17,wall)
        m.box(-a,a,-1.32,0,z*1.1,z*1.17,wall)
        domes.sign(m,-.55*a,-.14,z*.41,z*.39,"cross")


def _posts(m,w,d,z,wall,level):
    for i in range(-2,3):
        for j in (-1,1):
            x,y = i*w*.225,d*(.5+j*.46)
            m.lathe([(.37,0),(.37,.33),(.26,.39)],STONE,(x,y),8)
            m.lathe([(.235,.39),(.21,z)],RED,(x,y),12 if level else 6)
    m.box(-w*.5,w*.5,0,d,z-.64,z-.28,RED)


def _temple(m, kind, w, d, z, wall, roof, level):
    if kind == "hindu":
        y = d*.66
        for i in range(8):
            a = w*(.45-.044*i)
            t = z+i*2.35
            m.box(-a,a,y-a,y+a,t,t+2.35,wall)
            m.box(-a-.27,a+.27,y-a-.27,y+a+.27,t+1.93,t+2.35,STONE)
            if level:
                n = max(3,round(a*1.6))
                for u,v in tower_tops.SIDES:
                    q = Mesh(m.tag)
                    for j in range(n):
                        x = a*((2*j+1)/n-1)
                        q.box(x-.31,x+.31,-.27,0,t,t+1.24,wall)
                        q.slab([(x-.44,t+1.22),(x+.44,t+1.22),(x,t+1.84)],-.34,0,STONE,back=True)
                        if level==2:
                            q.box(x-.18,x+.18,-.34,-.27,t+.18,t+1.02,WOOD)
                    m.add(q,(v*a,y-u*a,0),(u,v))
        domes.bulb(m,(0,y),z+18.8,w*.147,2,wall,level)
        domes.sign(m,0,y,z+20.8,1.3,"pin")
        return
    n = 5 if kind=="pagoda" else 1
    for j in range(n):
        k = 1-.105*j
        t = z+j*4.4
        if j:
            m.box(-w*k*.38,w*k*.38,d*(.5-.38*k),d*(.5+.38*k),t-3.85,t,wall)
        if not j:
            _posts(m,w*k,d*k,t,wall,level)
        domes.swept(m,0,d/2,t,w*1.32*k,d*1.32*k,2.7 if n==5 else 6.1,roof,level)
    if kind=="pagoda":
        t += 2.7
        m.lathe([(.22,t),(.065,t+5.25)],GOLD,(0,d/2),8)
        for i in range(9):
            r = .86-i*.067
            m.lathe([(r,t+.43*i+.6),(r*.72,t+.43*i+.73)],GOLD,(0,d/2),12)


class _Site:
    """A slot survives changes of detail. Edits are applied after placement, in world metres."""
    def __init__(self, kind, level, seed):
        self.kind, self.s, self.level = kind,TYPES[kind],level
        self.rng = random.Random(seed)
        self.wall,self.roof = choice("wall",self.s.wall),choice("roof",self.s.roof)
        self.names, self.said, self.mesh = [],set(),Mesh()

    def piece(self,name,what="wall"):
        if name not in self.names:
            self.names.append(name)
        return Mesh(self.names.index(name)*STEP+WHAT[what])

    def facade(self,name,e,low,top,mode="windows",wall=None,overlay=False,head=None):
        wall = wall or self.wall
        head = head or self.s.head
        length,h = S.length(e),top-low
        if h<=0 or length<.001:
            return
        door = mode in ("door","grille")
        n = 1 if door else max(1,min(30,round(length/(3.9 if h<11 else 5.1))))
        span = length/n
        dx,dy = S.direction(e)
        for j in range(n):
            pos = (e[0][0]+j*span*dx,e[0][1]+j*span*dy,0)
            q = self.piece(f"{name}/{j}","door" if door else "wall")
            if not self.level or mode=="blank" or span < 1.3 or h < 1.45:
                if not overlay:
                    q.face([(0,0,low),(span,0,low),(span,0,top),(0,0,top)],wall,top=top)
            else:
                tall = head=="pointed"
                w = min(span*.51,h*.38,2.9 if tall else 1.68)
                sill = low+h*.23
                win = h*.62
                if door:
                    w = min(span*.48,3.8,h*.47)
                    sill,win = low,min(h*.81,max(2.42,w*1.68))
                if self.kind=="concrete" and not door:
                    w = .59
                bay(q,span,low,top,w,sill,win,head,wall,self.level,mode,overlay)
            self.mesh.add(q,pos,(dx,dy))

    def hall(self,name,w,d,z,x=0,y=0,door=True,pitch=None,low=0,side="windows"):
        a = w/2
        pitch = self.s.pitch if pitch is None else pitch
        ring = S.rect(x-a,y,x+a,y+d)
        for i,e in enumerate(S.edges(ring)):
            mode = "blank" if i%2==0 else side
            if not i and door:
                mode = "grille" if self.kind=="chapel" else "door"
            self.facade(f"{name}/face/{i}",e,low,z,mode)
        m = self.piece(name+"/roof","roof")
        if pitch:
            _gable(m,w,d,z,a*math.tan(math.radians(pitch)),self.wall,self.roof)
        else:
            m.box(-a-.1,a+.1,-.1,d+.1,z-.14,z,self.roof)
        if self.level:
            m.box(-a-.11,a+.11,-.11,d+.11,z-.25,z-.14,STONE)
            if low==0:
                for s in (-1,1):
                    m.box(a*s-.09,a*s+.09,0,d,0,.4,STONE)
        self.mesh.add(m,(x,y,0))

    def default(self):
        k,s,l = self.kind,self.s,self.level
        w,d,z = s.width,s.depth,s.eaves
        if k in EAST:
            self.hall("hall",w*(.72 if k!="hindu" else 1),d*(.7 if k!="hindu" else 1),z,
                      y=d*(.15 if k!="hindu" else 0))
            m = self.piece("temple","roof")
            _temple(m,k,w,d,z,self.wall,self.roof,l)
            self.mesh.add(m)
            return
        if k in MOSQUES or k in ("russian","greek"):
            self.cross_or_dome()
            return
        twin = k in ("romanesque","cathedral","synagogue")
        tower = min(w*.29 if twin else w*.48,s.height*.22)
        front = tower if s.crown and not twin and k not in ("steeple","stave") else 0
        back = d-w*.21 if s.apse else d
        nave = w*.55 if s.aisles else w
        if k=="stave":
            for j,(scale,low,top) in enumerate(((1,0,2.5),(.74,2.5,6.4),(.45,6.4,10.6))):
                self.hall(f"stage/{j}",w*scale,d*scale,top,y=d*(1-scale)/2,door=j==0,
                          pitch=54,low=low,side="blank")
            m = self.piece("spire","roof")
            tower_tops.tower(m,2.5,7.8,"helm",self.wall,self.roof,l)
            self.mesh.add(m,(0,d/2,11.2))
            return
        self.hall("nave",nave,back-front,z,y=front,door=not front,
                  side="blank" if s.aisles or k=="chapel" else "windows")
        if s.aisles:
            self.aisles(nave,front,back)
        if s.apse:
            self.apse(nave,back,d)
        if s.crown:
            for j,x in enumerate((-(w-tower)*.5,(w-tower)*.5) if twin else (0,)):
                m = self.piece(f"tower/{j}")
                roof = choice("roof","sheet green") if k=="alpine" else self.roof
                symbol = "" if k=="synagogue" else "vane" if k=="brick" else "cross"
                tower_tops.tower(m,tower,s.height,s.crown,self.wall,roof,l,bool(front),s.head,symbol)
                self.mesh.add(m,(x,tower*.5 if front else tower*.46,0))
        m = self.piece("front","gable")
        _front(m,k,nave,z,self.wall,self.roof,l)
        if k == "bell_wall":
            tower_tops.bell_wall(m,3.2,self.wall,l)
            self.mesh.add(m,(0,0,z+w*.5*math.tan(math.radians(s.pitch))))
        else:
            if k in ("chapel","baroque"):
                domes.sign(m,0,0,z+nave*.5*math.tan(math.radians(s.pitch)),min(2,w*.25),"cross")
            self.mesh.add(m)

    def aisles(self,nave,front,back):
        z,w = self.s.eaves,self.s.width
        a,b = nave/2,w/2
        outer = z*.49
        flying = self.kind in ("cathedral","gothic")
        start = max(front,w*.29 if self.kind in ("cathedral","romanesque") else 0)
        transept = (.62*back,.62*back+.62*nave) if flying else (back,back)
        for s in (-1,1):
            for j,(y,end) in enumerate(((start,transept[0]),(transept[1],back))):
                length = end-y
                if length < 1:
                    continue
                name = f"aisle/{s}/{j}"
                def line(x):
                    return [(s*x,y),(s*x,end)][::s]
                self.facade(name,line(b),0,outer)
                self.facade(name+"/high",line(a),z*.7,z,overlay=True)
                m = self.piece(name+"/roof","roof")
                m.slab([(a*s,z*.69),(b*s,outer),(b*s,outer+.19),(a*s,z*.69+.19)][::s],
                       y,end,self.roof,back=True)
                m.box(min(a*s,b*s),max(a*s,b*s),y,end,0,outer,self.wall,skip="lr")
                self.mesh.add(m)
                if self.level:
                    n = max(1,round(length/(3.9 if outer<11 else 5.1)))
                    for i in range(n+1):
                        m = self.piece(f"{name}/pier/{i}")
                        buttress.pier(m,z*(.65 if flying else .48),self.wall,self.level,b-a if flying else 0)
                        self.mesh.add(m,(s*b,y+i*length/n,0),(-s,0))
            if flying:
                y,end = transept
                x1,x2 = sorted((s*a,s*(b+2)))
                m = self.piece(f"transept/{s}")
                m.box(x1,x2,y,end,0,z*.9,self.wall)
                self.mesh.add(m)
                q = self.piece(f"transept/{s}/roof","roof")
                _gable(q,end-y,x2-x1,.9*z,.28*nave,self.wall,self.roof)
                if self.level:
                    rose(q,0,z*.57,nave*.21,self.level==2)
                self.mesh.add(q,(s*(b+2),(y+end)/2,0),(0,s))

    def apse(self,w,back,d):
        z = self.s.eaves*.83
        arc = [(w*.43*math.cos(i*math.pi/6),back+(d-back)*math.sin(i*math.pi/6)) for i in range(7)]
        m = self.piece("apse/roof","roof")
        for i,e in enumerate(zip(arc,arc[1:])):
            self.facade(f"apse/{i}",e,0,z)
            m.face([(*e[0],z),(*e[1],z),(0,back,z+w*.25)],self.roof)
        self.mesh.add(m)

    def cross_or_dome(self):
        k,s = self.kind,self.s
        w,d,z = s.width,s.depth,s.eaves
        if k=="greek":
            self.hall("nave",w*.46,d,z)
            for i in (-1,1):
                m = self.piece(f"arm/{i}")
                m.box(-d*.22,d*.22,0,w*.28,0,z,self.wall,skip="f")
                _gable(m,d*.44,w*.28,z,d*.1,self.wall,self.roof)
                self.mesh.add(m,(i*w/2,d*.5,0),(0,i))
                self.facade(f"arm/{i}/end",[(i*w/2,d*.28),(i*w/2,d*.72)][::i],0,z)
        else:
            self.hall("hall",w,d if not s.apse else d*.85,z)
        if s.apse:
            self.apse(w,.85*d,d)
        r,h = {"mosque":(.45,.57),"cascade":(.28,.44),"russian":(.184,.78),
               "greek":(.212,.52),"maghreb":(.115,.17),"egypt":(.33,.56)}[k]
        group = [(0,d*.5,r*w,h*w)]
        if k in ("cascade","russian"):
            for i in (-1,1):
                for j in (-1,1):
                    group.append((i*w*.31,d*(.5+j*.28),w*(.145 if k=="cascade" else .122),w*(.186 if k=="cascade" else .54)))
        if k=="cascade":
            for dx,dy in tower_tops.SIDES:
                group.append((dx*w*.375,d*(.5+dy*.375),w*.122,w*.125))
        for j,(x,y,radius,high) in enumerate(group):
            m = self.piece(f"dome/{j}","roof")
            domes.dome(m,(x,y),z,radius,high,self.wall,self.roof,self.level,k)
            self.mesh.add(m)
        if k in MOSQUES:
            r = w*{"maghreb":.112,"egypt":.079,"mosque":.066,"cascade":.035}[k]
            for j,x in enumerate((w/2+r,-w/2-r) if k=="cascade" else (w/2+r,)):
                m = self.piece(f"minaret/{j}")
                tower_tops.minaret(m,r,s.height,s.crown,self.wall,self.roof,self.level)
                self.mesh.add(m,(x,r,0))

    def yard(self,ring,blocked,forecourt):
        x0,y0,x1,y1 = S.bbox(ring)
        x = (x0+x1)/2
        left,right,front,back = x0-10,x1+10,y0-12,y1+5
        lot = S.rect(left,front,right,back)
        if any(S.overlap(lot,q,0) for q in blocked):
            self.said.add("Left out the yard because its site is occupied.")
            return
        edges = [((left,front),(x-1.6,front)),((x+1.6,front),(right,front)),*S.edges(lot)[1:]]
        for j,(a,b) in enumerate(edges):
            m = self.piece(f"yard/wall/{j}","fence")
            m.plank(a,b,0,.35,0,1.04,self.wall)
            m.plank(a,b,-.05,.4,1.04,1.13,STONE)
            self.mesh.add(m)
        m = self.piece("yard/path","path")
        m.box(x-1.22,x+1.22,front,y0,0,.035,choice("roof","gravel grey"))
        self.mesh.add(m)
        if forecourt:
            m = self.piece("yard/fountain")
            m.box(-3.5,3.5,-4,4,0,.045,STONE)
            m.lathe([(2,0),(2,.48),(1.77,.5),(1.76,.31)],STONE,n=24,caps=(False,False))
            m.lathe([(1.76,.30),(1.76,.32)],choice("frame","steel #4b9398"),n=24)
            m.lathe([(.52,.3),(.22,.94),(.88,1.24),(.89,1.37),(.19,1.36),(.11,1.85),(0,1.98)],STONE,n=24)
            self.mesh.add(m,(x+5,y0-6,0))
        else:
            m = self.piece("yard/gate","gate")
            for s in (-1,1):
                for t in (0,1):
                    m.box(1.48*s-.12,1.48*s+.12,t-.1,t+.1,0,2.4,WOOD)
                m.box(1.48*s-.14,1.48*s+.14,-.27,1.27,2.22,2.45,WOOD)
            _gable(m,3.55,1.36,2.45,1.12,WOOD,self.roof)
            self.mesh.add(m,(x,front,0))
            for s in (-1,1):
                for i in range(min(7,int((y1-y0)/2.8))):
                    m = self.piece(f"yard/stone/{s}/{i}")
                    w = self.rng.uniform(.25,.39)
                    m.box(-w,w,-.77,.84,0,.12,STONE)
                    m.box(-w,w,.65,.82,.12,.87,STONE)
                    m.slab([(a-w,b+.78) for a,b in arch(2*w,.39,"round")],.65,.82,STONE,back=True)
                    self.mesh.add(m,((x0-3 if s<0 else x1+3),y0+1.5+2.8*i,0))
        for i in (-1,1):
            for j in range(3):
                m = self.piece(f"yard/tree/{i}/{j}","plants")
                h = self.rng.uniform(5,7) if j else 9
                m.lathe([(.25,0),(.14,h*.67)],WOOD,n=8)
                for k in range(7 if self.level else 1):
                    a = k*2.4
                    r = (1.75 if not j else .81)*self.rng.uniform(.8,1.2)
                    at = (math.cos(a)*r*.66,math.sin(a)*r*.66) if k else (0,0)
                    t = h*(1-.067*k)
                    m.lathe([(0,t*.43),(r,t*.58),(r*.87,t*.84),(.3*r,t),(0,t*1.04)],
                            choice("wall",f"render_rough {['#344928','#465929','#536930'][k%3]}"),at,9)
                self.mesh.add(m,((left+3 if i<0 else right-3),y0-5+j*(y1-y0+4)/3,0))


def path_end(ring):
    a,b,c,_ = S.bbox(ring)
    return dict(line=[((a+c)/2,b),((a+c)/2,b-12)],level=.035,width=2.44,cross_fall=0,direction=(0,-1),surface="gravel")


def _records(parts, solid, level, site):
    if not isinstance(parts,B.Building):
        yield from parts
        return
    site.said.update(parts.left_out)
    meta = parts.more.get("real_parts",{})
    for p in parts.parts:
        info = meta.get(p.id,{})
        looks = {**parts.looks,**p.looks}
        role = info.get("role",p.id.split("_")[0])
        source = info.get("source",p.id)
        z = B.eaves(p)
        rise = info["rise"] if "rise" in info else max(B.roof_height(p),p.roof.parapet)
        for msg in info.get("guesses",()):
            site.said.add(f"{source} guess – {msg}")
        yield dict(id=source, role=role, outline=p.outline, yards=p.yards, base=p.base, height=z+rise,
                   rise=rise, roof=info.get("shape",p.roof.type), wall=looks.get("wall"), cover=looks.get("roof"),
                   shell=solid(parts,p,level=("far","normal","near")[level]) if solid else None,
                   joint=[j for j,f in enumerate(p.walls) if f.role in ("joint","party")])


def _mapped(site,record):
    name = str(record["id"])
    ring = S.clean([tuple(p) for p in record["outline"]])
    if len(ring)<3 or abs(S.area(ring))<.1 or S.self_crossing(ring):
        site.said.add(f"Skipped invalid outline {name}.")
        return []
    ring = S.ccw(ring)
    role = record.get("role","nave")
    wall = choice("wall",record["wall"]) if record.get("wall") else site.wall
    roof = choice("roof",record["cover"]) if record.get("cover") else site.roof
    base = float(record.get("base",0))
    top = float(record.get("height",base+site.s.eaves))
    if not math.isfinite(top+base) or top<=base:
        site.said.add(f"Skipped invalid height of {name}.")
        return []
    h = top-base
    family = site.kind
    level = site.level
    shell = record.get("shell")
    shape = record.get("roof","flat")
    centre = S.centre(ring)
    radius = S.to_ring(centre,ring)
    edge = S.edges(ring)[0]
    axis = S.direction(edge)
    guessed = min(.38*h,radius) if shape!="flat" else 0
    rise = max(0,min(h,float(record.get("rise",guessed))))
    z = top-rise
    m = site.piece(name)
    if shell is not None:
        data = shell.to_mesh()
        for tri in data.tri_verts:
            pts = [tuple(v) for v in data.vert_properties[tri,:3]]
            m.face(pts,roof if min(p[2] for p in pts)>=z-.001 else wall)
    elif role in ("tower","minaret") and "roof" not in record and S.inside(centre,ring):
        if role=="minaret":
            tower_tops.minaret(m,radius,h,site.s.crown if family in MOSQUES else "turkish",wall,roof,level)
        else:
            tower_tops.tower(m,2*radius,h,site.s.crown or "needle",wall,roof,level,
                             symbol="" if family=="synagogue" else "cross")
        site.mesh.add(m,(*centre,base),axis)
        return ring
    else:
        yards = [S.cw([tuple(p) for p in r]) for r in record.get("yards",())]
        flat = B.Part(outline=ring,yards=yards,heights=[h-rise],base=base)
        if shape in ("dome","onion","cone","spire","pyramid") and S.inside(centre,ring) and rise:
            if shape in ("dome","onion"):
                domes.bulb(m,centre,z,radius,rise,roof,level,shape=="onion")
            else:
                for a,b in S.edges(ring):
                    m.face([(*a,z),(*b,z),(*centre,top)],roof)
                flat = None
        elif rise:
            # Roof solver handles re-entrant plans. Scale its vertical component to the mapped ridge.
            flat.roof = B.Roof(type="gable" if shape in ("gable","gabled") else "hip",pitch=35,
                               ends=[0,2] if shape in ("gable","gabled") and len(ring)==4 else [])
        if flat:
            faces = B.roof_faces(flat)
            if not faces:
                site.said.add(f"{name} roof could not be pitched. Flat cap at mapped height.")
                z = top
                flat.roof = B.Roof()
                flat.heights = [h]
                faces = B.roof_faces(flat)
            peak = max((p[2] for f in faces or [] for p in f.points),default=z)
            for f in faces or []:
                m.face([(x,y,z+(t-z)*rise/(peak-z) if peak>z else t) for x,y,t in f.points],roof)
        for yard in yards:
            for a,b in S.edges(yard):
                m.face([(*a,base),(*b,base),(*b,z),(*a,z)],wall)
    site.mesh.add(m)
    for i,e in enumerate(S.edges(ring)):
        if i in record.get("joint",()):
            continue
        if role in ("tower","minaret"):
            if shell is None:
                site.facade(f"{name}/shaft/{i}",e,base,z,"blank",wall)
            if level and z-base>4:
                site.facade(f"{name}/bell/{i}",e,base+.67*(z-base),z,"louvre",wall,True)
                if i==0 and role=="tower" and family not in MOSQUES:
                    q = site.piece(name+"/clock","bell")
                    tower_tops.clock(q,S.length(e)/2,base+.53*(z-base),min(.18*S.length(e),.095*(z-base)),level==2)
                    site.mesh.add(q,(*e[0],0),S.direction(e))
        else:
            mode = "door" if i==0 and role in ("nave","main","porch") and not base else "windows"
            site.facade(f"{name}/face/{i}",e,base,z,mode,wall,shell is not None)
    return ring


def _edited(site,edits):
    m = site.mesh
    if edits:
        out = Mesh()
        c = 0
        for i,n in enumerate(m.N):
            name = site.names[m.tags[i]//STEP]
            rules = [edit for prefix,edit in edits.items() if name==prefix or name.startswith(prefix+"/")]
            pts = m.V[c:c+n]
            uv = m.UV[c:c+n]
            c += n
            if any(rule.get("delete") for rule in rules):
                continue
            look = m.looks[m.look[i]]
            for rule in rules:
                if "move" in rule:
                    dx,dy,dz = rule["move"]
                    pts = [(x+dx,y+dy,z+dz) for x,y,z in pts]
                if "look" in rule:
                    look = choice(look[0],rule["look"])
            out.tag,out.one = m.tags[i],m.own[i]
            out.face(pts,look,uv,m.top[i],m.smooth[i])
        m = out
    # Continuous horizontal courses across bay boundaries. Mesh's generic UV follows
    # the longest edge, which is upright for a church window or tower.
    c = 0
    for i,n in enumerate(m.N):
        if m.looks[m.look[i]][0] == "wall":
            pts = m.V[c:c+n]
            a,b = max(zip(pts,pts[1:]+pts[:1]),key=lambda e: math.dist(e[0][:2],e[1][:2]))
            if math.dist(a[:2],b[:2]) > .01 and max(q[2] for q in pts)-min(q[2] for q in pts)>.01:
                dx,dy = S.direction((a[:2],b[:2]))
                if dx<0 or (dx==0 and dy<0):
                    dx,dy = -dx,-dy
                m.UV[c:c+n] = [(x*dx+y*dy,z) for x,y,z in pts]
        c += n
    return m.pack()


def draw(kind="", *, outline=(), parts=(), tags=None, country="", year=0, seed=0, level="full", yard=False,
         blocked=(), edits=None, night=False, solid=None):
    """Make an invented building or dress a supplied plan. All map coordinates are in one local frame."""
    from .building_draw import Drawn
    tags = tags or {}
    style = kind or choose(tags,country,year)
    level = {"block":0,"far":0,"light":1,"normal":1,"full":2,"near":2}.get(level,level)
    if level not in (0,1,2):
        raise ValueError("Choose block, light or full.")
    site = _Site(style,level,seed)
    if not kind:
        site.said.add(f"Guessed {style} from place and use.")
    s = site.s
    if parts or len(outline):
        if not parts:
            shape = tags.get("roof:shape","gabled" if s.pitch else "flat")
            rise = min(S.length(S.edges(outline)[0])*.5*math.tan(math.radians(s.pitch)),s.eaves)
            try:
                height = float(tags["height"])
            except (KeyError,ValueError,TypeError):
                height = s.eaves+rise
                site.said.add("Guessed the height from the style.")
            parts = [dict(id="main",outline=outline,height=height,roof=shape,wall=tags.get("wall"),cover=tags.get("cover"))]
        ring = [p for r in _records(parts,solid,level,site) for p in _mapped(site,r)]
    else:
        site.said.add("Guessed the plan and sizes from the style.")
        site.default()
        ring = S.rect(-s.width/2,0,s.width/2,s.depth)
    if ring and yard and level:
        site.yard(ring,blocked,style in MOSQUES or style in EAST or style=="synagogue")
    result = Drawn(level,_edited(site,edits or {}),[],site.names,site.said,site.rng.random())
    result.night = bool(night)
    return result


def apply_glass(drawing, mesh, material):
    """After buildings.mesh, supply bpy.data.materials.new or a keyed factory. No borrowed lights."""
    glaze(mesh,drawing.mesh,material,drawing.night)
