"""A slow turn under the tractor. Run after pictures.py, with ffmpeg on PATH."""
from collections import defaultdict
from math import cos, sin, tau
import subprocess

from pictures import OUT, INK, kit, mesh, render, make, truck, np, T, lines, ImageDraw, font


def prepare():
    lay = truck("long_round")
    parts, doors, _ = make(lay, "long_round")
    net = lines.truck(lay)
    spec, plan = T.running_gear(lay, {p.node for p in parts}, doors)
    flex = {line.shape for line in net.lines.values() if line.loop}
    groups = defaultdict(list)
    for p in parts:
        if p.name not in flex and p.V[:,0].min() < -1.05:
            groups[p.node].append(p)
    # A paint witness along each half of the steel shaft, turning with it.
    for node in ("shaft_1", "shaft_1.end"):
        a = np.array(doors[node].pivot)
        u = np.array(doors[node].far[1:])
        v = np.cross(u, [0, 1, 0])
        r = .041 if node.endswith("end") else .058
        a -= v*r
        side = 1 if node.endswith("end") else -1
        groups[node].append(kit.tube("WITNESS", "orange_plate",
                                     [a+side*u*t for t in (.175, .68)], .008, 7, node))
    return lay, net, spec, plan, {n:mesh(q) for n,q in groups.items()}


def movie():
    lay, net, spec, plan, groups = prepare()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
           "-r", "18", "-i", "-", "-c:v", "libx264", "-threads", "2", "-crf", "18", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(OUT/"drive.mp4")]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pipe:
        for i in range(108):
            phase = i/108
            rev = 3.9*(1-cos(tau*phase))/2
            turn = T.drive(lay, rev, gear=1.5)
            travel = [[0.,0.]]
            lo,hi = spec["axles"][1]["travel"]
            for_angle = lambda a: sin(a)*(hi if sin(a)>0 else -lo)
            travel.append([for_angle(2*tau*phase+a) for a in (0.,.62)])
            m = T.pose(spec, plan, turn, travel)
            groups["flex"] = mesh(T.moving_lines(net, m))
            im, _ = render(groups, (.29,-.48,-1), (1280,720), (-2.96,0,.62), 3.35, m)
            d = ImageDraw.Draw(im)
            d.rectangle((0,0,1280,66),fill=INK)
            d.rectangle((0,656,1280,720),fill=INK)
            d.text((32,14), "04  /  Drive and suspension", font=font(29,True),fill="white")
            d.text((1248,17), "Forward" if phase<.5 else "Reverse", font=font(26,True),anchor="ra",fill="#ffb571")
            for x,label in [(32,f"Shaft   {turn['shaft_1']:.2f} turns"), (464,f"Wheel   {turn['wheel_rl']:.2f} turns"),
                            (863, "Axle   %+.0f / %+.0f mm" % tuple(1000*t for t in travel[1]))]:
                d.text((x,673),label,font=font(23,True),fill="white")
            if i in (0,12,36,54,78):
                im.save(OUT/f"frame{i}.jpg",quality=90)
            pipe.stdin.write(im.tobytes())
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("Movie encoding failed.")


if __name__ == "__main__":
    movie()
