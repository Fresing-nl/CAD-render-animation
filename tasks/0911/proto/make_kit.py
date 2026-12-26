"""Round 3: the parts the app builds its trucks and trailers from, and the rules by which they go together -> kit.json + kit.bin for the
configurator in the game.   ~/venv/bin/python make_kit.py <out>

The app makes a vehicle from a list of choices; here it is asked over and over with other choices, and every part (and every number: axles,
doors, hinges, sizes) is kept with the choices it depends on. Then 100 vehicles with choices drawn at random are put together by those rules
and compared with what the app itself makes of the same choices: they must be the same, part for part."""
import itertools, json, os, random, sys, time
from multiprocessing import get_context
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.expanduser("~/w/all"), HERE]

T_FIELDS = {"cab": 0, "bumper": 0, "grille": 0, "headlamps": 0, "visor": 0, "mirrors": 0, "axles": ("4x2", "6x2", "6x4", "6x2_steered", "4x4", "8x4"), "body": 0, "rim": 0, "guards": 0,
            "+roof": "light_bar", "+front": "bull_bar", "+behind": "stack"}
BODIES = {"truck_town": ("tractor", "box", "curtain"), "truck_site": ("tractor", "tipper", "flat")}          # (each other body wants its own cab back: 18 s and 1 MB a time)
S_FIELDS = {"body": 0, "rim": 0, "guards": 0, "lift": 0, "steering": ("stiff", "self"), "lamps": 0, "+under": "spare_wheel"}
DESIGNS = [("truck", d) for d in ("truck_long_round", "truck_long_square", "truck_town", "truck_site", "truck_electric", "truck_old_bonnet")] + [
    ("semi_curtain", "semi_curtain_long"), ("semi_box", "semi_box_long"), ("semi_reefer", "semi_reefer_long"), ("semi_flat", "semi_flat_long"), ("semi_container", "semi_container_long"),
    ("semi_tipper", "semi_tipper_round"), ("semi_tipper", "semi_tipper_box"), ("semi_tank", "semi_tank_fuel"), ("semi_tank", "semi_tank_silo"), ("semi_low", "semi_low_ramps")]
TITLES = {"cab": "Cab", "bumper": "Bumper", "grille": "Grille", "headlamps": "Headlamps", "visor": "Sun visor", "mirrors": "Mirrors", "axles": "Axles", "body": "Body", "rim": "Rims", "guards": "Mudguards", "+roof": "Light bar on the roof",
          "+front": "Bull bar", "+behind": "Exhaust stack", "lift": "Lifting axle", "steering": "Steered axle", "stand": "Legs", "lamps": "Rear lamps", "+under": "Spare wheel"}


T0 = time.time()


BROKEN = {("truck_old_bonnet", "lamp_blocks")}      # the app itself stops on this one ("NoneType has no attribute lamp"): reported in the study
PLACES = {"axles", "body", "guards", "+behind"}      # these and the cab decide together where a thing stands on a truck's frame


class Learn:
    def __init__(self, kind, design):
        import make_vehicles as M
        self.M, self.V, self.SP = M, M.V, M.SP
        self.kind, self.design = kind, design
        os.makedirs("/tmp/tr/kit", exist_ok=True)
        sp = self.V.new(kind, design=design)
        self.fields, self.words = {}, {}
        for f, only in (T_FIELDS if kind == "truck" else S_FIELDS).items():
            if design == "truck_electric" and f == "+behind":              # (no exhaust stack on an electric truck)
                continue
            if kind == "truck" and f == "body":
                only = BODIES.get(design, ("tractor",))
            q = self.SP.field_of(sp, f.lstrip("+"))
            if q is None or f.lstrip("+") not in {x.id for x in self.SP.fields(sp)}:
                continue
            if f[0] == "+":
                if any(o.id == only for o in q.options):
                    self.fields[f] = [False, only]
                    self.words[f] = [(False, "No", .7), (only, "Yes", .3)]
            else:
                fit = {o.id for o in self.SP.options(sp, f)}                 # (what this design can have at all)
                o = [o for o in q.options if o.id in fit and (not only or o.id in only) and (design, o.id) not in BROKEN]
                if len(o) > 1:
                    self.fields[f] = [x.id for x in o]
                    self.words[f] = [(x.id, x.label, x.weight) for x in o]
        self.names = list(self.fields)
        # a cab in which everything is the usual comes from the app as one whole shape, any other as its loose parts: with one small thing
        # never the usual it is always the loose parts (one set of cabs instead of two, and no part that depends on all choices at once)
        self.fixed = {"body": "tractor"} if kind == "truck" else {}
        for f in ("hatch", "foglamps", "markers"):
            o = [o.id for o in self.SP.options(sp, f) if o.id != "standard"] if kind == "truck" and self.SP.field_of(sp, f) else []
            if o:
                self.fixed[f] = o[0]
                break
        self.base = {}
        for f in self.names:
            self.base[f] = self.fields[f][0] if f[0] == "+" else "tractor" if f == "body" and "tractor" in self.fields[f] else (sp[f] if sp.get(f) in self.fields[f] else self.fields[f][0])
        self.seen, self.specs, self.shapes, self.why = {}, {}, {}, {}
        self.asked = self.built = self.news = 0

    def legal(self, c):
        """The app's own list for these choices; None when it says they do not go together."""
        key = tuple(c[f] for f in self.names)
        if key not in self.specs:
            self.asked += 1
            own = dict(self.fixed)
            own |= {f.lstrip("+"): [c[f]] if f[0] == "+" else c[f] for f in self.names if f[0] != "+" or c[f]}
            out = None
            try:
                sp = self.V.new(self.kind, design=self.design, **own)
                if all((c[f] in [self.SP.entry(e)[0] for e in sp.get(f[1:]) or []]) if f[0] == "+" and c[f] else f[0] == "+" or sp.get(f) == c[f] for f in self.names):
                    out = sp
                else:
                    self.why[key] = "does not go together"
            except ValueError as e:
                self.why[key] = str(e)
            self.specs[key] = out
        return self.specs[key]

    def make(self, c):
        """The app's vehicle for these choices as a set of facts."""
        key = tuple(c[f] for f in self.names)
        if key not in self.seen:
            sp = self.legal(c)
            self.seen[key] = None if sp is None else self.facts(sp)
            self.built += 1
        return self.seen[key]

    def facts(self, sp):
        d = self.SP.design_of(sp)
        lay = d.frame.layout(sp)
        w = self.M.assembly.put_together(d.frame.drawn(sp, True).pieces(), lay.axle_list(), lay.size(), *d.frame.limits, "/tmp/tr/kit", True)
        num = lambda x: json.dumps(x, sort_keys=True, default=lambda o: float(o) if hasattr(o, "item") else list(o))
        out = set()
        many = {}
        for n in w.rows:
            for r in w.rows[n]:
                k = ("part", n, r.shape, r.part, tuple(round(float(x), 4) for x in r.at), tuple(int(x) for x in r.turn))
                many[k] = many.get(k, 0) + 1
                out.add(k + (many[k],))                              # (the same part twice in one place would be two facts)
                self.shapes[(r.shape, r.part, wheel_side(n, r.turn))] = w.shapes[r.shape].data
        m = w.meta
        for i, a in enumerate(m["axles"]):
            out.add(("axle", i, num(a)))
        for k, q in m["doors"].items():
            out.add(("move", k, num({**self.M.move(q), "words": self.M.WORDS.get(k, "Door")})))
        for k, q in m["pivots"].items():
            out.add(("pivot", k, num(q)))
        for k, q in m["size"].items():
            out.add(("size", k, num(q)))
        out.add(("steer", "", num(m["steer"])))
        out.add(("couplings", "", num({k: list(v) for k, v in (self.SP.trait(sp, "couplings") or {}).items()})))
        out.add(("hitch", "", num(self.SP.trait(sp, "hitch"))))
        return frozenset(out)

    def drawn(self, rnd, fixed=None, tries=60):
        """Choices drawn at random that go together."""
        for _ in range(tries):
            c = {f: rnd.choice(self.fields[f]) if rnd.random() < .6 else self.base[f] for f in self.names}
            c.update(fixed or {})
            if self.legal(c) is not None:
                return c
        c = {**self.base, **(fixed or {})}
        return c if self.legal(c) is not None else None

    def touch(self, c, on):
        """Which facts change with which field, seen from these choices."""
        have = self.make(c)
        for f in self.names:
            for o in self.fields[f]:
                if o != c[f]:
                    other = self.make({**c, f: o})
                    if other is not None:
                        for x in have ^ other:
                            s = on.setdefault(x, set())
                            s.add(f)
                            if self.kind == "truck" and s & PLACES and not (x[0] == "part" and x[1].startswith("wheel")):
                                s |= (PLACES | {"cab"}) & set(self.names)
                            elif self.kind == "truck" and x[0] == "part" and x[1].startswith("wheel"):
                                s |= {"axles", "rim"} & set(self.names)

    def learn(self):
        rnd = random.Random(self.design)
        on = {x: set() for x in self.make(self.base) or ()}
        assert on, self.why
        self.touch(self.base, on)
        for _ in range(8):
            self.touch(self.drawn(rnd), on)
        tables = {}
        exam = random.Random("exam" + self.design)
        right = 0
        while right < 300:
            while True:
                groups = {tuple(sorted(s)) for s in on.values()} - set(tables)
                if not groups:
                    break
                for g in groups:
                    if os.environ.get("SAY"):
                        print(self.design, g, np.prod([len(self.fields[f]) for f in g], dtype=int), round(time.time() - T0, 1), self.built, flush=True)
                    rows = tables[g] = {}
                    for vals in itertools.product(*(self.fields[f] for f in g)):
                        c = {**self.base, **dict(zip(g, vals))}
                        if self.legal(c) is None:
                            c = self.drawn(rnd, dict(zip(g, vals)), 40)
                        if c is None:
                            continue
                        rows[vals] = self.make(c)
                        if any(x not in on for x in rows[vals]):
                            for x in rows[vals]:
                                on.setdefault(x, set())
                            self.touch(c, on)
            # an exam: a vehicle drawn at random; what it gets wrong is looked at closer
            c = {f: exam.choice(self.fields[f]) for f in self.names}
            if self.legal(c) is None:
                continue
            real = self.make(c)
            sure = {x for x, s in on.items() for g in [tuple(sorted(s))] if x in tables[g].get(tuple(c[f] for f in g), ())}
            if sure == real:
                right += 1
            else:
                right = 0
                if os.environ.get("SAY"):
                    d = [x for x in sure ^ real]
                    print(self.design, "EXAM", len(d), {k: v for k, v in c.items() if v != self.base[k]}, [(str(x)[:90], x in real, sorted(on.get(x, ()))) for x in d[:2]], round(time.time() - T0), flush=True)
                for x in real:
                    on.setdefault(x, set())
                self.touch(c, on)
        # what does not go together, two by two
        no = []
        for a, b in itertools.combinations(self.names, 2):
            for x in self.fields[a]:
                for y in self.fields[b]:
                    if self.drawn(rnd, {a: x, b: y}, 25) is None:
                        key = tuple({**self.base, a: x, b: y}[f] for f in self.names)
                        no.append([a, x, b, y, self.why.get(key, "")])
        never = [[f, o] for f in self.names for o in self.fields[f] if all([f, o, b, y] in [q[:4] for q in no] or [b, y, f, o] in [q[:4] for q in no] for b in self.names if b != f for y in self.fields[b][:]) and len(self.names) > 1]
        for f, o in never:
            self.fields[f].remove(o)
        no = [q for q in no if [q[0], q[1]] not in never and [q[2], q[3]] not in never]
        rules = {}
        for x, s in on.items():
            g = tuple(sorted(s))
            yes = tuple(v for v, have in tables[g].items() if x in have)
            if yes:
                rules.setdefault((g, None if len(yes) == len(tables[g]) else yes), []).append(x)
        self.rules, self.no = rules, no
        # the proof
        rnd = random.Random("proof" + self.design)
        self.good = self.bad = self.refused = 0
        faults = []
        for i in range(300):
            if self.good + self.bad >= 100:
                break
            c = {f: rnd.choice(self.fields[f]) for f in self.names}
            self.settle(c)
            real = self.make(c)
            if real is None:
                self.refused += 1
                faults.append(self.why.get(tuple(c[f] for f in self.names)))
                continue
            mine = {x for (g, yes), xs in rules.items() if yes is None or tuple(c[f] for f in g) in yes for x in xs}
            if mine == real:
                self.good += 1
            else:
                self.bad += 1
                faults.append([str(x)[:110] for x in list(mine ^ real)[:3]])
        self.faults = faults
        return self

    def settle(self, c):
        """As the game does it: of two choices that do not go together the second goes back to the usual one or the first that fits."""
        for _ in range(4):
            q = next((q for q in self.no if c[q[0]] == q[1] and c[q[2]] == q[3]), None)
            if q is None:
                return
            f = q[2]
            for o in [self.base[f]] + self.fields[f]:
                if not any((n[0] == f and n[1] == o and c[n[2]] == n[3]) or (n[2] == f and n[3] == o and c[n[0]] == n[1]) for n in self.no):
                    c[f] = o
                    break
            else:
                c[q[0]] = self.base[q[0]]


def wheel_side(node, turn):
    """On which side of a wheel's own drawing the outside of the vehicle is: 1, -1; 0 = no wheel."""
    return (1 if node.endswith("l") else -1) * int(turn[1]) if node.startswith("wheel") else 0


def one(job):
    import bpy  # noqa: F401
    t = time.time()
    L = Learn(*job).learn()
    M = L.M
    meshes = {}
    for (shape, part, wheel), data in L.shapes.items():
        for lv in ("near", "light"):
            a = data.get(f"{lv}:{part}" if part else lv)
            if a is None or not len(a["T"]):
                continue
            V, N, T, mats, zones = a["V"].astype("f4"), a["N"].astype("f4"), a["T"].astype("i4"), a["mat"], a["zone"]
            if lv == "light" and wheel:
                T, mats, back = M.outward(V, T, mats, wheel)
                zones = np.concatenate([zones, zones[back]])
            glass = np.isin(mats, [i for i, k in enumerate(M.looks.KEYS) if k in M.looks.GLASS])
            out = []
            for want in (False, True):
                tt, mat, zone = T[glass == want], mats[glass == want], np.clip(zones[glass == want], 0, 3)
                if not len(tt):
                    out.append(None)
                    continue
                key = tt.ravel().astype("i8") * 4096 + np.repeat(mat.astype("i8") * 4 + zone, 3)
                u, inv = np.unique(key, return_inverse=True)
                v, mz = u // 4096, u % 4096
                uv = np.stack([(mz // 4 + .5) / len(M.looks.KEYS), (mz % 4 + .5) / 4], 1).astype("f4")
                out.append((V[v], np.round(N[v], 2).astype("f4"), uv, inv.reshape(-1, 3)[:, ::-1].astype("i4")))
            meshes[f"{shape}|{part}|{wheel}|{lv}"] = out
            if lv == "light":                                             # and for far away the skin round each lump of it
                ps, tag = [], {}
                for k in np.unique(mats.astype("i8") * 4 + np.clip(zones, 0, 3)):
                    look = M.looks.KEYS[k // 4]
                    tag.setdefault(k % 4, []).append((look, V, N, T[mats.astype("i8") * 4 + np.clip(zones, 0, 3) == k]))
                got = [(look, z, A, B, C) for z, ps in tag.items() for look, A, B, C in M.blocks(ps)]
                if got:
                    n = np.cumsum([0] + [len(q[2]) for q in got])
                    uv = np.concatenate([np.tile(((M.looks.KEYS.index(q[0]) + .5) / len(M.looks.KEYS), (q[1] + .5) / 4), (len(q[2]), 1)) for q in got]).astype("f4")
                    meshes[f"{shape}|{part}|{wheel}|far"] = [(np.concatenate([q[2] for q in got]).astype("f4"), np.concatenate([q[3] for q in got]).astype("f4"), uv, np.concatenate([q[4][:, ::-1] + n[i] for i, q in enumerate(got)]).astype("i4")), None]
    d = L.SP.design(job[1])
    facts = []
    for (g, yes), xs in L.rules.items():
        facts.append({"on": g, "any": yes, "parts": [[x[1], x[2], x[3], wheel_side(x[1], x[5]), x[4], x[5]] for x in xs if x[0] == "part"], "facts": [[x[0], x[1], json.loads(x[2])] for x in xs if x[0] != "part"]})
    info = {"kind": job[0], "design": job[1], "title": d.title, "fields": [{"id": f, "title": TITLES[f], "options": [list(w) for w in L.words[f] if w[0] in L.fields[f]]} for f in L.names], "usual": L.base, "no": L.no, "rules": facts}
    print(f"{job[1]}: {len(L.names)} choices, {np.prod([len(v) for v in L.fields.values()]):,.0f} ways, the app asked {L.asked} x, {len(meshes)} meshes, {len(L.no)} pairs that do not go; proof: {L.good} the same, {L.bad} not, {L.refused} refused by the app; {time.time() - t:.0f} s", L.faults[:3], flush=True)
    return info, meshes


def main(out, only):
    jobs = [j for j in DESIGNS if not only or j[1] in only]
    with get_context("spawn").Pool(int(os.environ.get("AT_ONCE", 4))) as pool:
        got = pool.map(one, jobs, 1)
    import make_vehicles as M, pickle
    os.makedirs(os.path.join(out, "designs"), exist_ok=True)              # (each design is kept, so that one can be made again by itself)
    for j, g in zip(jobs, got):
        pickle.dump(g, open(os.path.join(out, "designs", j[1]), "wb"))
    names = [j[1] for j in DESIGNS if os.path.exists(os.path.join(out, "designs", j[1]))]
    got = [pickle.load(open(os.path.join(out, "designs", d), "rb")) for d in names]
    at, blob, designs, n = {}, [], [], 0
    for info, meshes in got:
        designs.append(info)
        for k, two in meshes.items():
            if k in at:
                continue
            at[k] = []
            for q in two:
                if q is None:
                    at[k].append(None)
                    continue
                at[k].append([n, len(q[0]), len(q[3]) * 3])
                for i, x in enumerate(q):
                    if i < 2:                                             # (steps of 0.03 mm, normals of 1/128: half the size in a zip)
                        x = (np.round(x * (32768, 128)[i]) / (32768, 128)[i]).astype("f4")
                    b = x.tobytes()
                    blob.append(b)
                    n += len(b)
    names = {k: i for i, k in enumerate(at)}
    keys = sorted({k.rsplit("|", 1)[0] for k in at})
    num = {k: i for i, k in enumerate(keys)}
    for d in designs:
        for r in d["rules"]:
            r["parts"] = [[p[0], num[f"{p[1]}|{p[2]}|{p[3]}"], p[4], p[5]] for p in r["parts"] if f"{p[1]}|{p[2]}|{p[3]}" in num]
    looks = [[k, *(M.rows((1, 1, 1)).get(k, ((.1, .1, .1), .5, 0)))] for k in M.looks.KEYS]
    kit = {"designs": designs, "looks": looks, "meshes": [[at.get(f"{k}|near"), at.get(f"{k}|light"), at.get(f"{k}|far")] for k in keys]}
    json.dump(kit, open(os.path.join(out, "kit.json"), "w"), separators=(",", ":"))
    open(os.path.join(out, "kit.bin"), "wb").write(b"".join(blob))
    print(len(keys), "parts,", round(n / 1e6, 1), "MB,", os.path.getsize(os.path.join(out, "kit.json")) // 1000, "kB of rules")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
