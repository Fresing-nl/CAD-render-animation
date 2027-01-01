"""Measure longitudinal boundaries and the aperture on each near mesh.
Run from the root with the project Python. Output EDGES.md alongside this file.
"""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path.cwd()))
from fresing_render.core import tunnel_rules as R, tunnel_ways as T, tunnel_kinds as K


def measure(*lines):
    longest = turn = 0.
    for q in lines:
        segments = np.diff(q,axis=0)
        lengths = np.linalg.norm(segments,axis=1)
        if not len(lengths):
            continue
        longest = max(longest,float(lengths.max()))
        directions = segments[lengths>1e-8]/lengths[lengths>1e-8,None]
        if len(directions)>1:
            dots = np.sum(directions[1:]*directions[:-1],axis=1)
            turn = max(turn,float(np.degrees(np.arccos(np.clip(dots.min(),-1,1)))))
    return f"{longest:.3f} / {turn:.2f}"


def run():
    out = ["# Close edges in metres and degrees", "",
           "Longest sampled segment / largest change of direction. Near detail on a 90 m bend, "
           "90 one-metre chords of radius 260 m. Both sides and both ends, including twin tubes. "
           "Each apron meets a smooth six-metre earth bank. Box corners and spring lines are intentional. "
           "Numbers describe the section and ground boundaries, excluding separate fittings and trim.", "",
           "| Section | Bore outline | Kerb, drain, edge line and track run | Approach edges | Top of retaining walls |",
           "|---|---:|---:|---:|---:|"]
    angle = np.arange(90)/260
    q = np.vstack((np.zeros(3), np.cumsum(np.column_stack((np.cos(angle),np.sin(angle),np.zeros(90))),axis=0)))
    route = T._Line(q)
    def ground(x,y):
        v = (q[-1,0]-x)*np.cos(angle[-1])+(q[-1,1]-y)*np.sin(angle[-1])
        a = np.clip(1+np.minimum(x,v)/6,0,1)
        return 11*a*a*(3-2*a)
    for name in R.SECTIONS:
        tags = {"tunnel":"yes","tunnel:section":name}
        t = T.build(name,q,tags,ground,detail="near")
        assert not t.reason,t.reason
        c = K.choose(tags,"",None)
        s = route.samples(.75)
        # All swept boundaries share the same frames. Include the two outer
        # walks as well as the markings and the edges of the usable way.
        edges = [route.xyz(np.column_stack((s,np.full_like(s,y+offset),np.zeros_like(s))))
                 for offset in c.centres for y in np.linspace(-c.half,c.half,17)]
        banks,aprons = [],[]
        for index,(cut,end,outer) in enumerate(zip(t.cuts,t.ends,t.approaches)):
            # Use the vertices of the actual return, including the two wing
            # tops. Each tube starts its two approaches at opposite stations.
            prefix = f"{t.name}/{index//2}/"
            mat = "rock" if c.kind == "rock" else "wall"
            part = next(p for p in t.parts if p.name == prefix+mat)
            station = part.local[:,0]
            outside = station <= 0 if index%2 == 0 else station >= route.length
            for i,j in ((0,3),(1,2)):
                vector = cut[j]-cut[i]
                length = np.linalg.norm(vector)
                delta = part.co[:,:2]-cut[i]
                dist = delta @ (vector/length)
                ortho = delta @ (vector[::-1]*[-1,1]/length)
                on = outside & (abs(ortho)<1e-6) & (dist>=-1e-6) & (dist<=length+1e-6)
                pts = part.co[on]
                along = dist[on]
                order = np.lexsort((-pts[:,2],along.round(6)))
                _,indices = np.unique(along[order].round(6),return_index=True)
                assert len(indices) >= 60
                edge = pts[order[indices]]
                banks.append(edge)
                aprons.append(np.column_stack((edge[:,:2],np.linspace(end.level,outer.level,len(edge)))))
        out.append(f"| {name} | {measure(c.profile(80))} | {measure(*edges)} | {measure(*aprons)} | {measure(*banks)} |")
    Path(__file__).with_name("EDGES.md").write_text("\n".join(out)+"\n", encoding="utf-8")


if __name__ == "__main__":
    run()
