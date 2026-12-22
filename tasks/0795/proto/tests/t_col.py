# known behaviour of the real sand (Newton): a round column collapses; a heap's rest slope. CPU, small.
import sys,time,numpy as np; sys.path[:0]=['dev/grains']
import warp as wp; wp.config.quiet=True
import newton; from newton.solvers import SolverImplicitMPM as S
def run(R,H,a,mu=.68,T=1.4,dt=.01):
    b=newton.ModelBuilder(); S.register_custom_attributes(b); b.add_ground_plane(cfg=newton.ModelBuilder.ShapeConfig(mu=.7))
    g=np.arange(-R,R,a)+a/2; z=np.arange(0,H,a)+a/2; X,Y,Z=np.meshgrid(g,g,z,indexing='ij'); ok=X**2+Y**2<R*R; q=np.stack([X[ok],Y[ok],Z[ok]],1); n=len(q)
    q+=np.random.default_rng(1).uniform(-.3,.3,q.shape)*a; q[:,2]=np.maximum(q[:,2],.2*a)
    b.add_particles(pos=q.tolist(),vel=np.zeros((n,3)).tolist(),mass=[1600*a**3]*n,radius=[a/2]*n); m=b.finalize(device='cpu'); m.set_gravity((0,0,-9.81)); m.mpm.friction.fill_(mu); m.mpm.yield_stress.fill_(0.); m.mpm.tensile_yield_ratio.fill_(0.)
    c=S.Config(); c.voxel_size=2*a; c.max_iterations=50; c.tolerance=1e-3; c.volume_recovery_time=.1; s=S(m,config=c); s0,s1=m.state(),m.state()
    for k in range(int(T/dt)): s.step(s0,s1,None,None,dt); s.project_outside(s1,s1,dt); s0,s1=s1,s0
    q=s0.particle_q.numpy(); r=np.hypot(q[:,0],q[:,1]); ro=np.percentile(r,98.5)
    bins=np.linspace(0,ro,9); top=np.array([np.percentile(q[(r>=u)&(r<v),2],97) if ((r>=u)&(r<v)).sum()>5 else np.nan for u,v in zip(bins[:-1],bins[1:])]); rc=(bins[1:]+bins[:-1])/2
    sl=np.degrees(np.arctan(-np.polyfit(rc[2:7],top[2:7],1)[0]))
    print("Newton column h/r %.1f (%d lumps): run-out %.2f x r (tests: %.2f), height %.2f x r, flank slope %.0f deg; speed left %.3f m/s"%(H/R,n,(ro-R)/R,1.24*H/R if H/R<1.7 else 1.6*(H/R)**.5,np.nanmax(top)/R,sl,np.abs(s0.particle_qd.numpy()).mean()),flush=True)
run(.5,.4,.045); run(.5,1.0,.055)
