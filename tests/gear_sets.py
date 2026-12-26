"""Task 0545 (from study 0503's sets.py) – the sets of the owner's pictures, in G1's format (invented gear and loads only).

(a) 4 legs + master link (G1's card "4 legs": crane hook → quad set → 4 chain legs → 4 shackles → 4 lift points)
(b) hoist + 2 legs, tall (the mock-up's card: crane hook → shackle → chain hoist → master link → 2 legs → shackles →
    lift points)
(c) 0478's (b) set: crane hook → shackle → chain hoist → quad set → legs to A, B + a short leg to a spreader with 2
    round slings → C, D (0478 drew a master link with 3 legs; G1's master link takes 2, so a quad set)
(s) spreader hung by two legs (the mock-up's "Spreader + 4": hook → shackle → master link → 2 legs → ONE spreader →
    4 round slings → 4 lift points) – each leg on its own top padeye (``in``, task 0545)
(u) a spreader under a spreader (tall)
(g) a group node "4-leg 10 mm" in a bigger set
(h) two hooks in tandem side by side
(40), (200) – big sets for the timings
"""
from __future__ import annotations

from fresing_render.core import gear_layout as TD
from fresing_render.core import lifting_set as _LS


def _G():
    return _LS


def _chain_leg(g, parent, port=None, name=None, length=2.5, shackle=True):
    leg = g.add("chain", grade=8, diameter=10, length=length, shorten_links=0)
    g.link(parent, leg, port)
    last = leg
    if shackle:
        s = g.add("shackle", wll=4.75, style="bow", pin="safety", mass=1.0)
        g.link(leg, s)
        last = s
    p = g.add("lift_point", name=name or TD.next_letter(g))
    g.link(last, p)
    return leg


def a_four_legs():
    return _G().template("4 legs")


def b_hoist_two_legs():
    G = _G().Graph()
    h = G.add("crane_hook", wll=10.0)
    s = G.add("shackle", wll=6.5, style="bow", pin="safety", mass=2.0)
    ho = G.add("hoist", ref="builtin:CH-5", chain_out=1.0)
    m = G.add("master_link", ref="builtin:ML8-10")
    G.link(h, s)
    G.link(s, ho)
    G.link(ho, m)
    _chain_leg(G, m, 0, "A")
    _chain_leg(G, m, 1, "B")
    return G


def c_0478_b():
    G = _G().Graph()
    h = G.add("crane_hook", wll=10.0)
    s = G.add("shackle", wll=6.5, style="bow", pin="safety", mass=2.0)
    ho = G.add("hoist", ref="builtin:CH-5", chain_out=1.0)
    q = G.add("quad_set", ref="builtin:QS8-10")
    G.link(h, s)
    G.link(s, ho)
    G.link(ho, q)
    _chain_leg(G, q, 0, "A", 2.2)
    _chain_leg(G, q, 1, "B", 2.2)
    leg = G.add("chain", grade=8, diameter=10, length=1.0, shorten_links=0)
    G.link(q, leg, 2)
    sp = G.add("spreader", wll=4.0, mass=120.0, top=[[0, 0, 0.1]], bottom=[[-0.7, 0, -0.1], [0.7, 0, -0.1]],
               height=0.2, cog=[0, 0, 0])
    G.link(leg, sp)
    for o, nm in enumerate("CD"):
        sl = G.add("round_sling", wll=2.0, length=1.2)
        G.link(sp, sl, o)
        p = G.add("lift_point", name=nm)
        G.link(sl, p)
    return G


def s_spreader_two_legs():
    G = _G().Graph()
    h = G.add("crane_hook", wll=10.0)
    s = G.add("shackle", wll=8.5, style="bow", pin="safety", mass=3.0)
    m = G.add("master_link", ref="builtin:ML8-10")
    G.link(h, s)
    G.link(s, m)
    a = G.add("chain", grade=8, diameter=10, length=2.0, shorten_links=0)
    b = G.add("chain", grade=8, diameter=10, length=2.0, shorten_links=0)
    G.link(m, a, 0)
    G.link(m, b, 1)
    sp = G.add("spreader", **TD.SPREADER)
    G.link(a, sp)
    G.links[-1]["in"] = 0
    G.link(b, sp)
    G.links[-1]["in"] = 1
    for o in range(4):
        sl = G.add("round_sling", wll=2.0, length=1.5)
        G.link(sp, sl, o)
        p = G.add("lift_point", name="ABCD"[o])
        G.link(sl, p)
    return G


def u_spreader_under_spreader():
    G = _G().Graph()
    h = G.add("crane_hook", wll=20.0)
    s = G.add("shackle", wll=12.0, style="bow", pin="safety", mass=5.0)
    m = G.add("master_link", ref="builtin:ML8-10")
    G.link(h, s)
    G.link(s, m)
    top = G.add("spreader", wll=16.0, mass=600.0, top=[[0, 0, 0.2]], bottom=[[-1.5, 0, -0.2], [1.5, 0, -0.2]],
                height=0.4, cog=[0, 0, 0])
    G.link(m, top)
    for o in range(2):
        leg = G.add("chain", grade=8, diameter=10, length=1.5, shorten_links=0)
        G.link(top, leg, o)
        sp = G.add("spreader", **TD.SPREADER)
        G.link(leg, sp)
        for k in range(2):
            sl = G.add("round_sling", wll=2.0, length=1.2)
            G.link(sp, sl, k)
            p = G.add("lift_point", name=TD.next_letter(G))
            G.link(sl, p)
    return G


def group_4leg():
    """The saved set "4-leg 10 mm" (crane hook as its start, as G1's groups need one)."""
    return _G().template("4 legs").data()


def g_group_in_bigger():
    G = _G().Graph()
    h = G.add("crane_hook", wll=10.0)
    s = G.add("shackle", wll=8.5, style="bow", pin="safety", mass=3.0)
    ho = G.add("hoist", ref="builtin:CH-5", chain_out=1.0)
    G.link(h, s)
    G.link(s, ho)
    gr = G.add("group", name="4-leg 10 mm", graph=group_4leg())
    G.link(ho, gr)
    for o in range(4):
        p = G.add("lift_point", name="ABCD"[o])
        G.link(gr, p, o)
    return G


def h_tandem():
    G = _G().Graph()
    for names in ("AB", "CD"):
        h = G.add("crane_hook", wll=10.0)
        m = G.add("master_link", ref="builtin:ML8-10")
        G.link(h, m)
        for o, nm in enumerate(names):
            _chain_leg(G, m, o, nm, 2.0)
    return G


def _quad_branch(G, parent, port, legs=4, sub=None):
    """shackle → quad set → ``legs`` chain legs with shackles, or → ``sub`` more branches (+ the rest as legs)."""
    s = G.add("shackle", wll=8.5, style="bow", pin="safety", mass=3.0)
    G.link(parent, s, port)
    q = G.add("quad_set", ref="builtin:QS8-10")
    G.link(s, q)
    for o in range(4):
        if sub and o < sub:
            _quad_branch(G, q, o)
        elif o < legs:
            _chain_leg(G, q, o)
    return q


def big(n: int):
    """An invented big frame lift: ~40 nodes (41) or ~200 nodes (190) of quad sets, legs, shackles and lift points."""
    G = _G().Graph()
    h = G.add("crane_hook", wll=50.0)
    q0 = G.add("quad_set", ref="builtin:QS8-10")
    G.link(h, q0)
    if n <= 60:
        _quad_branch(G, q0, 0)
        _quad_branch(G, q0, 1)
        _quad_branch(G, q0, 2, legs=2)
        _chain_leg(G, q0, 3)
    else:
        for o in range(4):
            _quad_branch(G, q0, o, legs=4, sub=3)
    return G


def w_web_slings_round_parts():
    """Task 0604b: two web slings under a master link, each choked twice round a part (the canvas dropped both kinds
    before)."""
    return _LS.round_part_set(2, "web_sling", wraps=2)


def r_round_and_chain_round_parts():
    """Task 0604b: a round sling in a basket and a chain choked, each round a part, under a hook."""
    G = _LS.Graph()
    top = G.add("crane_hook", wll=10.0)
    s = G.add("round_sling", wll=3.0, length=3.0)
    G.link(top, s, 0)
    G.link(s, G.add("round_part", name="A", hitch="basket", wraps=1, turn=15.0, pads=True))
    c = G.add("chain", grade=8, diameter=10, length=2.5, shorten_links=0)
    G.link(top, c, 1)
    G.link(c, G.add("round_part", name="B", hitch="choke", wraps=1, turn=0.0, choke_at=30.0, pads=False))
    return G


SETS = {"a": a_four_legs, "b": b_hoist_two_legs, "c": c_0478_b, "s": s_spreader_two_legs,
        "u": u_spreader_under_spreader, "g": g_group_in_bigger, "h": h_tandem,
        "w": w_web_slings_round_parts, "r": r_round_and_chain_round_parts}
