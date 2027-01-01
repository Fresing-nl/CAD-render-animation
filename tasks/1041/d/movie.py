"""15 seconds of split truck joints. Render each revision into its own REVIEW_DIR.
Compile tasks/1019/a/paint.cpp as paint.so there, then run with PYTHONPATH=.:tasks/1019/a.
"""
from collections import defaultdict
from math import cos, sin, tau
import subprocess
from PIL import ImageDraw
from pictures import OUT, INK, mesh, render, make, truck, np, T, lines, font
from fresing_render.core import vehicle_rig


def draw(name,title):
    lay = truck(name)
    ps, doors, _ = make(lay, name)
    net = lines.truck(lay)
    spec, plan = T.running_gear(lay, {p.node for p in ps}, doors)
    limit = vehicle_rig.largest_steer(spec)
    flex = {q.shape for q in net.lines.values() if q.loop}
    x = lay.axle_list()[-1].x
    groups = defaultdict(list)
    for p in ps:
        if p.name not in flex and p.V[:,0].min()<x+2.7 and p.V[:,0].max()>x-1.6:
            groups[p.node].append(p)
    groups = {k:mesh(v) for k,v in groups.items()}
    for i in range(120):
        t = i/119
        phase = tau*t
        steer = limit*sin(phase)
        turn = T.drive(lay, (1-cos(phase))*.57, gear=1.5, steer=steer)
        travel = []
        for j,a in enumerate(spec['axles']):
            lo,hi = a['travel']
            u = sin(phase+tau*.25*(j%2))
            travel.append([max(0,s)*hi-min(0,s)*lo for s in (u,-u)])
        m = T.pose(spec,plan,turn,travel,steer=steer)
        groups['flex'] = mesh(T.moving_lines(net,m))
        centre = x + (.75 if name=="site" else .28)
        im,_ = render(groups,(.22*cos(phase/2),-.46,-1.),(768,672),(centre,0,.62),3.38,m)
        d = ImageDraw.Draw(im)
        d.rectangle((0,0,768,56),fill=INK)
        d.text((24,12),title,font=font(25,True),fill="white")
        d.rectangle((0,618,768,672),fill=INK)
        d.text((24,630),"Rear axle     Left %+.0f mm     Right %+.0f mm"%tuple(1000*t for t in travel[-1]),
               font=font(23),fill="#d0eef4")
        yield im


if __name__ == "__main__":
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","768x672",
           "-r","24","-i","-","-c:v","libx264","-threads","2","-crf","16","-pix_fmt","yuv420p",str(OUT/"side.mp4")]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pipe:
        for name,title in (("long_round","Road tractor   4 × 2"),("site","Site tipper   8 × 4"),("electric","Electric drive   4 × 2")):
            for im in draw(name,title):
                pipe.stdin.write(im.tobytes())
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("Movie encoding failed")
