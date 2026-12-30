"""Water that moves round things on the graphics card (task 0862a): the twin of ``core/moving_water.py``.

``CardPatch`` is a ``Patch`` whose steps (``_run``) and foam (``_foam_drift``) are worked out by Blender's own compute
shaders (``gpu``): any card Blender runs on, no CUDA, no helper program. Same formulas in the same order – **change one,
change both**; ``tests/test_moving_water_card.py`` compares them. NumPy stays the reference and the way back: whatever goes
wrong on the card (no graphics, a driver that gives up), the patch goes on with the processor from where it stands, and
``CardPatch.trouble`` says why.

Tried on a software card (Mesa llvmpipe) only: not tried on a real card (task 0862a's report).

``patch_class()`` = the class to lay a patch with on this PC. To be called where Blender draws (the main thread); in a
background Blender after ``gpu.init()``.
"""

from __future__ import annotations

import numpy as np

from ..core import moving_water as W
from ..core.moving_water import EPS, F, G, Patch

# What the pictures (textures) hold, per cell; one row and column more than cells, for the edges:
#   s0 = depth, speed over the left edge, over the lower edge, what the border let in     st = ground, app's surface, lead
#   tt = what stands on the ground before / after, closed share before / after            hd = the push that holds the river
#   dr = the thin things' drag, their speed x, y                                          bs = –, the app's own speeds
#   q0 = water through the left / lower edge (after ``DEPTH``: the new depth in front of them)
HEAD = """
const float EPS = %r; const float G = %r; const float FULL = %r;
float vl(float a, float b){ float p=a*b; return p>0.0 ? 2.0*p/(a+b) : 0.0; }
#define P ivec2(gl_GlobalInvocationID.xy)
float bed(ivec2 q){ q=clamp(q,ivec2(0),N-1); vec4 t=texelFetch(tt,q,0); return texelFetch(st,q,0).r + t.r+(t.g-t.r)*mx; }
float al(ivec2 q){ q=clamp(q,ivec2(0),N-1); vec4 t=texelFetch(tt,q,0); return t.b+(t.a-t.b)*mx; }
float less_(ivec2 q){ return 1.0-FULL*al(q); }
float shut(ivec2 a, ivec2 b){ float x=max(al(a),al(b)); x*=x; return 1.0-x*x; }
""" % (float(EPS), float(G), float(W.FULL))

# 1: water through the left and lower edge of every cell
FLUX = HEAD + """
vec3 S(ivec2 q){ return texelFetch(s0,q,0).rgb; }
float dep(ivec2 q){ return S(q).r/less_(q); }
float srf(ivec2 q){ return dep(q) + bed(q); }
float face(ivec2 a, ivec2 b, ivec2 d, float w, int lo, int hi, int k){   // a before the edge, b behind it
  float sa=srf(a), sb=srf(b), ds=sb-sa, B=max(bed(a),bed(b)), s, hm;
  if(w>0.0){ float g = k-1>=lo+1 ? vl(ds, sa-srf(a-d)) : 0.0; s=sa+0.5*g; hm=dep(a); }
  else     { float g = k<=hi-2 ? vl(srf(b+d)-sb, ds) : 0.0; s=sb-0.5*g; hm=dep(b); }
  return min(max(s-B,0.0), hm*1.5)*shut(a,b);
}
void main(){
  ivec2 p=P; if(p.x>N.x||p.y>N.y) return;
  vec3 c=S(p); float qx=0.0,qy=0.0;
  if(p.y<N.y){
    if(p.x>0&&p.x<N.x) qx=c.g*face(p-ivec2(1,0),p,ivec2(1,0),c.g,0,N.x,p.x);
    else if(open_>0){ ivec2 e=p.x==0?p:p-ivec2(1,0); qx=c.g*S(e).r*shut(e,e); }
  }
  if(p.x<N.x){
    if(p.y>0&&p.y<N.y) qy=c.b*face(p-ivec2(0,1),p,ivec2(0,1),c.b,0,N.y,p.y);
    else if(open_>0){ ivec2 e=p.y==0?p:p-ivec2(0,1); qy=c.b*S(e).r*shut(e,e); }
  }
  imageStore(o,p,vec4(qx,qy,0,0));
}"""

# 2: no cell gives more than it has; the new depth
DEPTH = HEAD + """
vec2 Q(ivec2 q){ return texelFetch(q0,q,0).rg; }
float k(ivec2 c){ if(any(lessThan(c,ivec2(0)))||any(greaterThanEqual(c,N))) return 1.0;
  vec2 a=Q(c); float r=Q(c+ivec2(1,0)).r, u=Q(c+ivec2(0,1)).g;
  float ot=(max(r,0.0)-min(a.r,0.0)+max(u,0.0)-min(a.g,0.0))*dt/dx; float h=texelFetch(s0,c,0).r;
  return ot>h ? h/max(ot,1e-12) : 1.0; }
void main(){
  ivec2 p=P; if(p.x>N.x||p.y>N.y) return;
  ivec2 X=ivec2(1,0),Y=ivec2(0,1);
  float kc=k(p),kl=k(p-X),kd=k(p-Y),kr=k(p+X),ku=k(p+Y);
  vec2 q=Q(p); float l=q.r*(q.r>0.0?kl:kc), d=q.g*(q.g>0.0?kd:kc);
  float h=0.0;
  if(p.x<N.x&&p.y<N.y){
    float r=Q(p+X).r, u=Q(p+Y).g; r*=(r>0.0?kc:kr); u*=(u>0.0?kc:ku);
    h=max(texelFetch(s0,p,0).r+(l-r+d-u)*dt/dx,0.0);
    if(h>EPS) h+=dt*texelFetch(hd,p,0).r;
  }
  imageStore(o,p,vec4(h,l,d,0));
}"""

# 3: the new speeds + the border ring
SPEED = HEAD + """
vec3 S(ivec2 q){ return texelFetch(s0,q,0).rgb; }
vec3 D(ivec2 q){ return texelFetch(q0,q,0).rgb; }          // new depth, water through left / lower edge
float nU(ivec2 p, int a){                                   // a = 1: speed across x edges, 2: across y edges
  ivec2 A = a==1?ivec2(1,0):ivec2(0,1), C = a==1?ivec2(0,1):ivec2(1,0);
  int n = a==1?p.x:p.y, m = a==1?p.y:p.x, Nn = a==1?N.x:N.y, Nm = a==1?N.y:N.x;
  float w=S(p)[a];
  vec3 dp=D(p), dm=D(p-A);
  float B=max(bed(p),bed(p-A)), sp=dp.r/less_(p)+bed(p), sm=dm.r/less_(p-A)+bed(p-A);
  float px=max(sp,B)-max(sm,B), hm=0.5*(dp.r+dm.r);
  if(max(sp,sm)-B<=EPS || hm<=0.5*EPS || shut(p,p-A)<=0.02) return 0.0;
  // along: cell middles before and behind
  float wp=S(p+A)[a], wm=S(p-A)[a];
  float l0 = vl(wp-w, w-wm);
  float qp=0.5*(dp[a]+D(p+A)[a]), qm=0.5*(dm[a]+dp[a]);
  float lp = n+1<=Nn-1 ? vl(S(p+2*A)[a]-wp, wp-w) : 0.0;
  float lm = n-1>=1 ? vl(w-wm, wm-S(p-2*A)[a]) : 0.0;
  float cp = qp>0.0 ? w+0.5*l0 : wp-0.5*lp;
  float cm = qm>0.0 ? wm+0.5*lm : w-0.5*l0;
  float ad = qp*(cp-w)-qm*(cm-w);
  // across: the corners
  int o2=3-a;
  float wu = m+1<=Nm-1 ? S(p+C)[a] : w, wd = m-1>=0 ? S(p-C)[a] : w;
  float lc = (m>=1&&m<=Nm-2) ? vl(wu-w,w-wd) : 0.0;
  if(m+1<=Nm-1){ float q=0.5*(D(p+C-A)[o2]+D(p+C)[o2]);
    float lu=(m+1<=Nm-2)?vl(S(p+2*C)[a]-wu,wu-w):0.0;
    ad += q*((q>0.0? w+0.5*lc : wu-0.5*lu)-w); }
  if(m-1>=0){ float q=0.5*(D(p-A)[o2]+D(p)[o2]);
    float ld=(m-1>=1)?vl(w-wd,wd-S(p-2*C)[a]):0.0;
    ad -= q*((q>0.0? wd+0.5*ld : w-0.5*lc)-w); }
  float hs=max(hm,0.01);
  float Dp=(S(p+ivec2(1,0)).g-S(p).g+S(p+ivec2(0,1)).b-S(p).b)*(dp.r>0.01?1.0:0.0);
  float Dm=(S(p-A+ivec2(1,0)).g-S(p-A).g+S(p-A+ivec2(0,1)).b-S(p-A).b)*(dm.r>0.01?1.0:0.0);
  float r=w-dt/dx*(G*px+ad/hs)+DD*dt/dx*(Dp-Dm)+dt*texelFetch(hd,p,0)[a];
  float x=0.25*(S(p)[o2]+S(p-A)[o2]+S(p+C)[o2]+S(p+C-A)[o2]);
  float sp0=sqrt(w*w+x*x);
  vec4 nb=vec4(wp,wm,m+1<=Nm-1?S(p+C)[a]:0.0,m-1>=0?S(p-C)[a]:0.0);
  vec4 df=mix(vec4(0.0),nb-w,notEqual(nb,vec4(0.0)));
  if(w!=0.0) r+=min(NU*dt/(dx*dx)*sp0*hm,0.2)*dot(df,vec4(1.0));
  vec4 e=texelFetch(dr,p,0), f=texelFetch(dr,p-A,0);        // a thin thing pulls the water along with it
  float dg=0.5*(e.r+f.r), to=0.5*(e[a]+f[a]);
  if(dg>0.0){ float k=dt*dg*abs(to-w); r=(r+k*to)/(1.0+k); }
  r/=1.0+dt*n2*sp0/(hs*pow(hs,1.0/3.0));
  return clamp(r,-0.45*dx/dt,0.45*dx/dt);
}
void main(){
  ivec2 p=P; if(p.x>N.x||p.y>N.y) return;
  vec3 c=S(p); float h=D(p).r, u=c.g, v=c.b;
  if(p.y<N.y&&p.x>0&&p.x<N.x) u=nU(p,1);
  if(p.x<N.x&&p.y>0&&p.y<N.y) v=nU(p,2);
  float f=0.0;
  if(open_>0){
    vec4 s=texelFetch(st,p,0); float w=min(dt*12.0,1.0), a=s.b*w; vec4 b=texelFetch(bs,p,0);
    if(p.x<N.x&&p.y<N.y){ f=max(a*(max(s.g-bed(p),0.0)*less_(p)-h),-h); h+=f; }
    if(p.x>0&&p.x<N.x&&p.y<N.y) u+=max(a,texelFetch(st,p-ivec2(1,0),0).b*w)*(b.g-u);
    if(p.y>0&&p.y<N.y&&p.x<N.x) v+=max(a,texelFetch(st,p-ivec2(0,1),0).b*w)*(b.b-v);
  }
  imageStore(o,p,vec4(h,u,v,texelFetch(s0,p,0).a+f));
}"""


# 4: foam and the pattern's drift (``Patch._foam_drift``)
SURF = HEAD + """
vec3 S(ivec2 q){ return texelFetch(s0,q,0).rgb; }
vec4 rd(sampler2D t, vec2 f){ ivec2 i=ivec2(f); vec2 a=f-vec2(i);
  return mix(mix(texelFetch(t,i,0),texelFetch(t,i+ivec2(1,0),0),a.x),
             mix(texelFetch(t,i+ivec2(0,1),0),texelFetch(t,i+ivec2(1,1),0),a.x),a.y); }
float srf(ivec2 q){ return S(q).r/less_(q)+bed(q); }
void main(){
  ivec2 p=P; if(p.x>=N.x||p.y>=N.y){ return; }
  vec3 c=S(p); float ur=S(p+ivec2(1,0)).g, vu=S(p+ivec2(0,1)).b;
  vec2 w=0.5*vec2(c.g+ur,c.b+vu);
  vec2 f=clamp(vec2(p)-w*dt/dx, vec2(0), vec2(N)-1.001);
  float div=(ur-c.g+vu-c.b)/dx, gx=0.0, gy=0.0;
  if(p.x>0&&p.x<N.x-1) gx=(srf(p+ivec2(1,0))-srf(p-ivec2(1,0)))/(2.0*dx);
  if(p.y>0&&p.y<N.y-1) gy=(srf(p+ivec2(0,1))-srf(p-ivec2(0,1)))/(2.0*dx);
  float up=-(gx*w.x+gy*w.y), T=texelFetch(tw,p,0).r;
  float j=clamp(max(-div,0.0)*length(w)*JA-JB,0.0,1.0)+clamp(-up*JC-JD,0.0,1.0);
  if(c.r<=0.01||T>0.5) j=0.0;
  vec2 b0=texelFetch(bs,p,0).gb, b1=vec2(texelFetch(bs,p+ivec2(1,0),0).g,texelFetch(bs,p+ivec2(0,1),0).b);
  j*=clamp(length(w-0.5*(b0+b1))*2.0-0.4,0.0,1.0);
  float f0=rd(fc,f).r*fade; float fo=clamp(f0+j*(1.0-f0)*dt*JE*gain,0.0,1.0)*(1.0-texelFetch(st,p,0).b);
  imageStore(o,p,vec4(fo,0,0,0));
  vec4 k=rd(cc,f); if(new_.x>0) k.xy=vec2(0); if(new_.y>0) k.zw=vec2(0);
  imageStore(o2,p,k+vec4(w,w)*dt);
}"""


def _shader(src):
    import gpu
    inf = gpu.types.GPUShaderCreateInfo()
    inf.local_group_size(8, 8)
    inf.image(0, "RGBA32F", "FLOAT_2D", "o", qualifiers={"WRITE"})
    if "o2" in src:
        inf.image(1, "RGBA32F", "FLOAT_2D", "o2", qualifiers={"WRITE"})
        inf.push_constant("IVEC2", "new_")
        inf.push_constant("FLOAT", "fade")
        inf.push_constant("FLOAT", "gain")
    for i, n in enumerate(n for n in ("s0", "q0", "st", "tt", "hd", "bs", "dr", "fc", "cc", "tw") if n + "," in src):
        inf.sampler(i, "FLOAT_2D", n)
    inf.push_constant("IVEC2", "N")
    for n in ("dt", "dx", "mx", "n2"):
        inf.push_constant("FLOAT", n)
    inf.push_constant("INT", "open_")
    inf.compute_source(src)
    return gpu.shader.create_from_info(inf)


def sources() -> dict:
    """The four programs with the solver's own numbers written in."""
    speed = SPEED.replace("DD*", f"{float(W.DD)!r}*").replace("NU*", f"{float(W.NU)!r}*")
    surf = SURF
    for k in ("JA", "JB", "JC", "JD", "JE"):
        surf = surf.replace(k, repr(float(getattr(W, k))))
    return {"flux": FLUX, "depth": DEPTH, "speed": speed, "surf": surf}


_SH = {}


def shaders():
    if not _SH:
        _SH.update({k: _shader(s) for k, s in sources().items()})
    return _SH


def forget():
    """The programs belong to one run of the graphics: made again at the next need."""
    _SH.clear()
    _OK.clear()


def _tex(a):
    import gpu
    a = np.ascontiguousarray(a, F)
    return gpu.types.GPUTexture((a.shape[1], a.shape[0]), format="RGBA32F",
                                data=gpu.types.Buffer("FLOAT", a.size, a.reshape(-1)))


def _blank(w, h):
    import gpu
    return gpu.types.GPUTexture((w, h), format="RGBA32F")


def _read(t, h, w):
    b = t.read()
    b.dimensions = h * w * 4
    return np.array(b, dtype=F).reshape(h, w, 4)


class CardPatch(Patch):
    """The same patch; the steps of a picture are done on the card. Between pictures everything lies in the same NumPy
    arrays as the processor's: a state of the one goes on in the other."""

    CARD = True
    trouble = ""                                # why the card is not used (any more)

    def _pad(self, *layers):
        a = np.zeros((self.ny + 1, self.nx + 1, 4), F)
        for i, L in enumerate(layers):
            if L is not None:
                a[:L.shape[0], :L.shape[1], i] = L
        return a

    def _ready(self):
        g = getattr(self, "_g", None)
        if g is None:
            w, h = self.nx + 1, self.ny + 1
            g = self._g = dict(hd=_tex(self._pad(self.fh, self.fu, self.fv)), bs=_tex(self._pad(None, self.u0, self.v0)),
                               q=_blank(w, h), d=_blank(w, h), a=_blank(w, h), b=_blank(w, h), f2=_blank(w, h),
                               c2=_blank(w, h), of=None)
        if g["of"] is not self.s0:              # the ground changed: so did the surface the border leads back to
            g["st"], g["of"] = _tex(self._pad(self.b_ref, self.s0, self.lead)), self.s0
        return g

    def _go(self, s, dt, mx, out, out2=None, ints=(), floats=(), **smp):
        import gpu
        s.bind()
        s.image("o", out)
        if out2 is not None:
            s.image("o2", out2)
        for k, t in smp.items():
            s.uniform_sampler(k, t)
        for put, vals in ((s.uniform_int, (("N", (self.nx, self.ny)), ("open_", 0 if self.closed else 1), *ints)),
                          (s.uniform_float, (("dt", dt), ("dx", self.dx), ("mx", mx), ("n2", float(self.n2)), *floats))):
            for k, val in vals:
                try:
                    put(k, val)
                except ValueError:
                    pass                        # the compiler left it out (not used)
        gpu.compute.dispatch(s, (self.nx + 8) // 8, (self.ny + 8) // 8, 1)

    def _off(self, e):
        self.trouble = f"{type(e).__name__}: {e}"
        self._g = self._cur = None

    def _run(self, R0, R1, A0, A1, n, dt, drag):
        if not self.trouble:
            try:
                return self._run_card(R0, R1, A0, A1, n, dt, drag)
            except Exception as e:              # noqa: BLE001 – whatever the driver says, the water goes on
                self._off(e)
        return super()._run(R0, R1, A0, A1, n, dt, drag)

    def _run_card(self, R0, R1, A0, A1, n, dt, drag):
        g, sh = self._ready(), shaders()
        w, h = self.nx + 1, self.ny + 1
        tt = _tex(self._pad(R0, R1, A0, A1))
        dr = _tex(self._pad(*(drag or (None, None, None))))
        cur = _tex(self._pad(self.h, self.u, self.v))
        nxt = g["a"]
        for i in range(n):
            mx = (i + 1) / n
            self._go(sh["flux"], dt, mx, g["q"], s0=cur, st=g["st"], tt=tt)
            self._go(sh["depth"], dt, mx, g["d"], s0=cur, q0=g["q"], hd=g["hd"])
            self._go(sh["speed"], dt, mx, nxt, s0=cur, q0=g["d"], st=g["st"], tt=tt, hd=g["hd"], bs=g["bs"], dr=dr)
            cur, nxt = nxt, g["b"] if nxt is g["a"] else g["a"]
        R = _read(cur, h, w)
        if not np.isfinite(R).all():
            raise ArithmeticError("the card gave no numbers")
        self._cur, self._tt = cur, tt
        self.h = R[:-1, :-1, 0].copy()
        self.u = R[:-1, :, 1].copy()
        self.v = R[:, :-1, 2].copy()
        self.border += float(R[:-1, :-1, 3].sum(dtype=np.float64)) * self.dx ** 2

    def _well_up(self, dt):
        """The processor fills the hollows; the card's own copy of the water is brought up to date with it."""
        h, u = self.h, self.u
        super()._well_up(dt)
        if (self.h is not h or self.u is not u) and not self.trouble and getattr(self, "_cur", None) is not None:
            try:
                self._cur = _tex(self._pad(self.h, self.u, self.v))
            except Exception as e:              # noqa: BLE001
                self._off(e)

    def _foam_drift(self, dt, new):
        if self.trouble or not self.awake or getattr(self, "_cur", None) is None:
            return super()._foam_drift(dt, new)
        try:
            g = self._ready()
            w, h = self.nx + 1, self.ny + 1
            c = self.c
            self._go(shaders()["surf"], dt, 1.0, g["f2"], g["c2"], ints=(("new_", tuple(int(v) for v in new)),),
                     floats=(("fade", self.fades ** dt), ("gain", self.foam_gain)), s0=self._cur, tw=_tex(self._pad(self.pier)),
                     st=g["st"], bs=g["bs"], tt=self._tt, fc=_tex(self._pad(self.foam)),
                     cc=_tex(self._pad(c[0][..., 0], c[0][..., 1], c[1][..., 0], c[1][..., 1])))
            foam, C = _read(g["f2"], h, w)[:-1, :-1, 0].copy(), _read(g["c2"], h, w)[:-1, :-1]
        except Exception as e:                  # noqa: BLE001
            self._off(e)
            return super()._foam_drift(dt, new)
        self.foam, self.c = foam, [C[..., :2].copy(), C[..., 2:].copy()]


_OK = {}


def start() -> tuple:
    """(may the card be asked, why not). A Blender without a window starts the graphics first – not where that stops Blender
    itself: a Windows PC (or a Linux one without a display) that has no graphics card (task 0862b: the PC check's Blender
    on GitHub's Windows crashed in ``gpu.init``; a render server would in the queue)."""
    import os
    import sys

    import bpy
    if not bpy.app.background:
        return True, ""
    if not (sys.platform.startswith("linux") and os.environ.get("DISPLAY")):
        from . import render
        if os.environ.get("FRESING_SELFTEST_NO_GPU") == "1" or not render.cycles_devices():
            return False, "no graphics card and no window in this run"
    try:
        import gpu
        gpu.init()
    except Exception as exc:  # noqa: BLE001 - no graphics here
        return False, str(exc)
    return True, ""


def ready() -> tuple:
    """(can the card do it, why not): a small patch with a pile, worked out on both, must come out the same."""
    if "ok" not in _OK:
        a = np.arange(12) * (2 * np.pi / 12)
        pts = np.concatenate([np.stack([0.4 * np.cos(a), 0.4 * np.sin(a), np.full(12, z)], 1) for z in (-1.0, 1.0)])
        tri = [t for i in range(12) for j in [(i + 1) % 12] for t in ((i, j, 12 + j), (i, 12 + j, 12 + i))]
        tri += [t for i in range(1, 11) for t in ((0, i + 1, i), (12, 12 + i, 13 + i))]
        flat = np.zeros((32, 40), F)
        both = []
        for cls in (CardPatch, Patch):
            p = cls(0, 0, 0.1, flat - F(0.5), flat, np.full((32, 41), 0.8, F), np.zeros((33, 40), F), manning=0, waves=False)
            M = np.eye(4)
            M[:3, 3] = (2.0, 1.6, 0)
            things = [(W.Thing(pts, tri), M)]
            p.start(things)
            for _ in range(3):
                p.frame(things, spray=False)
            both.append(p)
        card, cpu = both
        far = max(float(np.abs(card.h - cpu.h).max()), 0.1 * float(np.abs(card.u - cpu.u).max()))
        why = card.trouble or ("" if far < 1e-3 else f"the card is {far * 1000:.1f} mm off")
        _OK["ok"] = (not why, why)
    return _OK["ok"]


def patch_class():
    """The class to lay a patch with: the card's when it can, else the processor's."""
    return CardPatch if ready()[0] else Patch
