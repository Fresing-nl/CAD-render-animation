"""Task 0588: the same strap and box in NVIDIA Newton's VBD solver, on the CPU (Warp's CPU back end, no graphics card).

Run with a Python that has newton 1.8.0 + warp-lang 1.20.0 (Apache-2.0), NOT the app's venv.
    python run_newton.py <case> [substeps=20 iterations=10 threads=]
"""
import json, os, sys, time
import numpy as np
import warp as wp
import newton
from scene import Scene
from measure import judge

cases = {
    "vbd_driven_sharp_2t": dict(edge_r=0.0, load=2000.0, driven=True),
    "vbd_free_sharp_50kg": dict(edge_r=0.0, load=50.0),
    "vbd_free_sharp_2kg": dict(edge_r=0.0, load=2.0),
    "vbd_driven_sharp_2t_slant30": dict(edge_r=0.0, load=2000.0, driven=True, slant_deg=30.0),
}
opts = dict(substeps=20, iterations=10, ke=5)
args = []
for a in sys.argv[1:]:
    if "=" in a:
        k, v = a.split("="); opts[k] = int(v)
    else:
        args.append(a)

res = {}
for name in args or list(cases):
    sc = Scene(**cases[name])
    P, tris, m, pinned, (nu, nv) = sc.grid()
    b = newton.ModelBuilder()
    hx, hy, hz = sc.box_half
    cfg = b.default_shape_cfg.copy()
    cfg.mu = sc.mu
    b.add_shape_box(-1, xform=wp.transform(wp.vec3(*sc.box_centre()), wp.quat_identity()), hx=hx, hy=hy, hz=hz, cfg=cfg)
    area_density = sc.lin_mass / sc.width
    E_t = sc.ea / sc.width                      # membrane stiffness, N/m
    b.add_cloth_mesh(pos=wp.vec3(0.0, 0.0, 0.0), rot=wp.quat_identity(), scale=1.0, vel=wp.vec3(0.0, 0.0, 0.0),
                     vertices=[wp.vec3(*p) for p in P], indices=tris.ravel().tolist(), density=area_density,
                     tri_ke=E_t, tri_ka=E_t, tri_kd=1.0e-4 * E_t, edge_ke=1.0e-2, edge_kd=0.0,
                     particle_radius=sc.h)
    idx = np.arange(nu * nv).reshape(nu, nv)
    mass = np.array(b.particle_mass)
    mass[idx[0]] = 0.0
    if sc.driven:
        mass[idx[-1]] = 0.0
    else:
        mass[idx[-1]] += sc.load / nv
    b.particle_mass = mass.tolist()
    flags = np.array(b.particle_flags)
    b.color(include_bending=True)
    model = b.finalize(device="cpu")
    model.soft_contact_ke = 10.0 ** opts["ke"]
    model.soft_contact_kd = 1.0e-3
    model.soft_contact_mu = sc.mu
    solver = newton.solvers.SolverVBD(model, iterations=opts["iterations"])
    s0, s1 = model.state(), model.state()
    control = model.control()
    pipe = newton.CollisionPipeline(model, soft_contact_gap=0.01)
    contacts = pipe.contacts()
    dt = 1.0 / sc.fps / opts["substeps"]
    frames = int(sc.fps * sc.seconds)
    end = idx[-1]
    drive = sc.driver(P[end]) if sc.driven else None
    ea_, eb_ = idx[-6:-1].ravel(), idx[-5:].ravel()
    t = 0.0
    t0 = time.perf_counter(); first = None
    for f in range(frames):
        for _ in range(opts["substeps"]):
            t += dt
            if sc.driven:
                q = s0.particle_q.numpy()
                eps = float((np.linalg.norm(q[ea_] - q[eb_], axis=1) / sc.cell - 1.0).mean())
                q[end] = drive.at(t, dt, eps)
                s0.particle_q.assign(q)
            s0.clear_forces()
            pipe.collide(s0, contacts)
            solver.step(s0, s1, control, contacts, dt)
            s0, s1 = s1, s0
        if f == 0:
            first = time.perf_counter() - t0      # includes compiling Warp's kernels once
            t1 = time.perf_counter()
    wall = time.perf_counter() - t1
    x = s0.particle_q.numpy().astype(float)
    r = judge(sc, x, tris, (nu, nv))
    r.update(options=opts, points=len(x), triangles=len(tris), frames=frames, first_frame_s=round(first, 1),
             wall_s_after_first=round(wall, 2), frames_per_s=round((frames - 1) / wall, 2),
             finite=bool(np.isfinite(x).all()), threads=os.environ.get("OMP_NUM_THREADS", "default"))
    res[name] = r
    np.savez_compressed(f"out_{name}.npz", x=x, tris=tris, shape=(nu, nv))
    print(name, json.dumps(r), flush=True)
old = json.load(open("newton_results.json")) if os.path.exists("newton_results.json") else {}
old.update({f"{n}|ke1e{opts['ke']}_s{opts['substeps']}_i{opts['iterations']}": r for n, r in res.items()})
json.dump(old, open("newton_results.json", "w"), indent=1)
