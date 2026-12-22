"""Task 0796 prototype: ``flowpatch.Patch``'s flow on the graphics card, with Blender's own compute shaders (``gpu``): any
card Blender 5.2 runs on, no CUDA, no helper program. Same formulas, same steps; NumPy stays the reference."""
import gpu
import numpy as np

import flowpatch as FP
from flowpatch import EPS, G

F = np.float32
HEAD = """
const float EPS = %g; const float G = %g;
float vl(float a, float b){ float p=a*b; return p>0.0 ? 2.0*p/(a+b) : 0.0; }
#define P ivec2(gl_GlobalInvocationID.xy)
float bed(ivec2 q){ q=clamp(q,ivec2(0),N-1); return texelFetch(st,q,0).r + mix(texelFetch(tt,q,0).r,texelFetch(tt,q,0).g,mx); }
""" % (EPS, G)

# 1: water through the left and lower edge of every cell
FLUX = HEAD + """
vec3 S(ivec2 q){ return texelFetch(s0,q,0).rgb; }
float srf(ivec2 q){ return S(q).r + bed(q); }
float face(ivec2 a, ivec2 b, ivec2 d, float w, int lo, int hi, int k){   // a before the edge, b behind it
  float sa=srf(a), sb=srf(b), ds=sb-sa, B=max(bed(a),bed(b)), s, hm;
  if(w>0.0){ float g = k-1>=lo+1 ? vl(ds, sa-srf(a-d)) : 0.0; s=sa+0.5*g; hm=S(a).r; }
  else     { float g = k<=hi-2 ? vl(srf(b+d)-sb, ds) : 0.0; s=sb-0.5*g; hm=S(b).r; }
  return min(max(s-B,0.0), hm*1.5);
}
void main(){
  ivec2 p=P; if(p.x>N.x||p.y>N.y) return;
  vec3 c=S(p); float qx=0.0,qy=0.0;
  if(p.y<N.y){
    if(p.x>0&&p.x<N.x) qx=c.g*face(p-ivec2(1,0),p,ivec2(1,0),c.g,0,N.x,p.x);
    else if(open_>0) qx=c.g*S(p.x==0?p:p-ivec2(1,0)).r;
  }
  if(p.x<N.x){
    if(p.y>0&&p.y<N.y) qy=c.b*face(p-ivec2(0,1),p,ivec2(0,1),c.b,0,N.y,p.y);
    else if(open_>0) qy=c.b*S(p.y==0?p:p-ivec2(0,1)).r;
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
  float B=max(bed(p),bed(p-A)), sp=dp.r+bed(p), sm=dm.r+bed(p-A);
  float px=max(sp,B)-max(sm,B), hm=0.5*(dp.r+dm.r);
  if(max(sp,sm)-B<=EPS || hm<=0.5*EPS) return 0.0;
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
    if(p.x<N.x&&p.y<N.y && texelFetch(tt,p,0).r==0.0){ f=max(a*(s.g-bed(p)-h),-h); h+=f; }
    if(p.x>0&&p.x<N.x&&p.y<N.y) u+=max(a,texelFetch(st,p-ivec2(1,0),0).b*w)*(b.g-u);
    if(p.y>0&&p.y<N.y&&p.x<N.x) v+=max(a,texelFetch(st,p-ivec2(0,1),0).b*w)*(b.b-v);
  }
  imageStore(o,p,vec4(h,u,v,texelFetch(s0,p,0).a+f));
}"""


# 4: foam and the pattern's drift (``Patch._surface``)
SURF = HEAD + """
vec3 S(ivec2 q){ return texelFetch(s0,q,0).rgb; }
vec4 rd(sampler2D t, vec2 f){ ivec2 i=ivec2(f); vec2 a=f-vec2(i);
  return mix(mix(texelFetch(t,i,0),texelFetch(t,i+ivec2(1,0),0),a.x),
             mix(texelFetch(t,i+ivec2(0,1),0),texelFetch(t,i+ivec2(1,1),0),a.x),a.y); }
float srf(ivec2 q){ return S(q).r+bed(q); }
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
  if(c.r<=0.01||T>0.02) j=0.0;
  vec2 b0=texelFetch(bs,p,0).gb, b1=vec2(texelFetch(bs,p+ivec2(1,0),0).g,texelFetch(bs,p+ivec2(0,1),0).b);
  j*=clamp(length(w-0.5*(b0+b1))*2.0-0.4,0.0,1.0);
  float f0=rd(fc,f).r*fade; float fo=clamp(f0+j*(1.0-f0)*dt*JE,0.0,1.0)*(1.0-texelFetch(st,p,0).b);
  imageStore(o,p,vec4(fo,0,0,0));
  vec4 k=rd(cc,f); if(new_.x>0) k.xy=vec2(0); if(new_.y>0) k.zw=vec2(0);
  imageStore(o2,p,k+vec4(w,w)*dt);
}"""


def _shader(src):
    inf = gpu.types.GPUShaderCreateInfo()
    inf.local_group_size(8, 8)
    inf.image(0, "RGBA32F", "FLOAT_2D", "o", qualifiers={"WRITE"})
    if "o2" in src:
        inf.image(1, "RGBA32F", "FLOAT_2D", "o2", qualifiers={"WRITE"})
        inf.push_constant("IVEC2", "new_")
        inf.push_constant("FLOAT", "fade")
    for i, n in enumerate(("s0", "q0", "st", "tt", "hd", "bs", "fc", "cc", "tw")):
        if n in src:
            inf.sampler(i, "FLOAT_2D", n)
    inf.push_constant("IVEC2", "N")
    for n in ("dt", "dx", "mx", "n2"):
        inf.push_constant("FLOAT", n)
    inf.push_constant("INT", "open_")
    inf.compute_source(src)
    return gpu.shader.create_from_info(inf)


_SH = {}


def shaders():
    if not _SH:
        src = SURF
        for k in ("JA", "JB", "JC", "JD", "JE"):
            src = src.replace(k, repr(float(getattr(FP, k))))
        _SH.update(surf=_shader(src), flux=_shader(FLUX), depth=_shader(DEPTH), speed=_shader(SPEED.replace("DD*", repr(FP.DD) + "*").replace("NU*", repr(FP.NU) + "*")))
    return _SH


def tex(a):
    a = np.ascontiguousarray(a, F)
    return gpu.types.GPUTexture((a.shape[1], a.shape[0]), format="RGBA32F",
                                data=gpu.types.Buffer("FLOAT", a.size, a.reshape(-1)))


def blank(w, h):
    return gpu.types.GPUTexture((w, h), format="RGBA32F")


def read(t, h, w):
    b = t.read()
    b.dimensions = h * w * 4
    return np.array(b, dtype=F, copy=True).reshape(h, w, 4) if not hasattr(b, "__array__") else \
        np.array(np.asarray(b), F).reshape(h, w, 4)


class GpuPatch(FP.Patch):
    """The same patch; only ``_run`` (the steps of a frame) is done on the card."""

    def _pad(self, *layers):
        a = np.zeros((self.ny + 1, self.nx + 1, 4), F)
        for i, L in enumerate(layers):
            if L is not None:
                a[:L.shape[0], :L.shape[1], i] = L
        return a

    def _ready(self):
        if getattr(self, "_g", None) is None:
            w, h = self.nx + 1, self.ny + 1
            self._g = dict(st=tex(self._pad(self.b0, self.s0, self.ring)), hd=tex(self._pad(self.fh, self.fu, self.fv)),
                           bs=tex(self._pad(None, self.u0, self.v0)), q=blank(w, h), d=blank(w, h), a=blank(w, h),
                           b=blank(w, h))
        return self._g

    def _go(self, s, dt, mx, out, out2=None, ints=(), floats=(), **smp):
        s.bind()
        s.image("o", out)
        if out2 is not None:
            s.image("o2", out2)
        for k, t in smp.items():
            s.uniform_sampler(k, t)
        for k, val in (("N", (self.nx, self.ny)), ("open_", 0 if self.closed else 1), *ints):
            try:
                s.uniform_int(k, val)
            except ValueError:
                pass                                      # the compiler left it out (not used)
        for k, val in (("dt", dt), ("dx", self.dx), ("mx", mx), ("n2", float(self.n2)), *floats):
            try:
                s.uniform_float(k, val)
            except ValueError:
                pass
        gpu.compute.dispatch(s, (self.nx + 8) // 8, (self.ny + 8) // 8, 1)

    def _run(self, T0, T1, n, dt, moved):
        g = self._ready()
        sh = shaders()
        w, h = self.nx + 1, self.ny + 1
        tt = self._tt = tex(self._pad(T0, T1))
        cur = tex(self._pad(self.h, self.u, self.v))
        nxt, spare = g["a"], g["b"]

        for i in range(n):
            mx = (i + 1) / n
            self._go(sh["flux"], dt, mx, g["q"], s0=cur, st=g["st"], tt=tt)
            self._go(sh["depth"], dt, mx, g["d"], s0=cur, q0=g["q"], st=g["st"], tt=tt, hd=g["hd"])
            self._go(sh["speed"], dt, mx, nxt, s0=cur, q0=g["d"], st=g["st"], tt=tt, hd=g["hd"], bs=g["bs"])
            cur, nxt, spare = nxt, spare, nxt if i else spare
            if nxt is cur:
                nxt = g["b"] if cur is g["a"] else g["a"]
        self._cur = cur
        R = read(cur, h, w)
        self.h = R[:-1, :-1, 0].copy()
        self.u = R[:-1, :, 1].copy()
        self.v = R[:, :-1, 2].copy()
        self.border += float(R[:-1, :-1, 3].sum(dtype=np.float64)) * self.dx ** 2

    def _surface(self, uc, vc, dt):
        g = self._ready()
        w, h = self.nx + 1, self.ny + 1
        new = []
        for p in (0, 1):
            ph0 = (self.t / FP.PHASE + 0.5 * p) % 1.0
            ph1 = ((self.t + dt) / FP.PHASE + 0.5 * p) % 1.0
            new.append(1 if ph1 < ph0 else 0)
        c4 = np.concatenate(self.c, axis=2)
        if "f2" not in g:
            g["f2"], g["c2"] = blank(w, h), blank(w, h)
        fc = tex(self._pad(self.foam))
        cc = tex(self._pad(*[c4[..., i] for i in range(4)]))
        self._go(shaders()["surf"], dt, 1.0, g["f2"], g["c2"], ints=(("new_", tuple(new)),),
                 floats=(("fade", FP.FADE ** dt),), s0=self._cur, tw=tex(self._pad(self.Tw)), st=g["st"], bs=g["bs"], tt=self._tt, fc=fc, cc=cc)
        self.foam = read(g["f2"], h, w)[:-1, :-1, 0].copy()
        C = read(g["c2"], h, w)[:-1, :-1]
        self.c = [C[..., :2].copy(), C[..., 2:].copy()]
        self.mix = 1 - abs(2 * (((self.t + dt) / FP.PHASE) % 1.0) - 1)
