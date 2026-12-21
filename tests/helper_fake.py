"""A stand-in for the open project, for the helper tool layer's tests (task 0774) – plain Python, no Blender.

``FakeProject`` answers ``core.helper_tools.Project`` from ``tests/data/helper/<model>.json`` (the parts of the test
crane / gantry as the import's tree gives them, which parts touch, the cylinder's stroke) and applies accepted
proposals to itself, so a replayed conversation sees its own earlier changes as the real app would after Accept.
``replay`` runs one recorded conversation (``tests/data/helper/asks.json``).
"""
from __future__ import annotations

import json
import math
import os
import re

from fresing_render.core import helper_tools as H

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "helper")
REPO = os.path.dirname(HERE)


def load(name: str) -> dict:
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


class FakeProject:
    def __init__(self, model: str, with_joints: bool = False):
        d = load(f"{model}.json")
        self.model = model
        self._parts = d["parts"]
        self.by_name = {p["name"]: p for p in self._parts}
        self.touches = d.get("touches") or {}
        self.cyl = d.get("cylinder")
        self.j: list = []
        self.cylinders: list = []
        self.cameras: list = []
        self.scenes: list = []
        self.anims: list = []
        self.labels: list = []
        self.hidden: set = set()
        self.looks: dict = {}
        self.scene: dict = {"light_look": "PRODUCT", "background": "COLOR", "sun_elevation": 35.0}
        self.queue: list = []
        self.lock = False
        self.off_rail = None            # set by a test: {"joint": …, "part": …, "by_mm": …}
        self.notes_ = [{"id": "n-1", "text": "the hook swings too fast here", "state": "open", "by": "Sebastian"}]
        if with_joints and d.get("lesson"):
            les = d["lesson"]
            for j in les["joints"]:
                k = j["kind"]
                self.j.append({"name": j["name"], "kind": k, "parts": list(j["parts"]), "value": 0.0,
                               "rides_on": j["rides_on"],
                               "limits": [H._to_app(k, x) for x in j["limits_user"]]})
            self.cylinders += les["cylinders"]
            self.anims += [dict(a, steps=[{"label": s} for s in a["steps"]]) for a in les["animations"]]

    # ---------------------------------------------------------------- Project
    def parts(self):
        return [dict(p) for p in self._parts]

    def joints(self):
        return [dict(j, parts=list(j["parts"]), limits=list(j["limits"]) if j["limits"] else None) for j in self.j]

    def summary(self):
        return {"cameras": list(self.cameras), "scenes": list(self.scenes),
                "animations": [{"name": a["name"], "steps": [s["label"] for s in a["steps"]],
                                "captions": a["captions"], "built": a["built"]} for a in self.anims],
                "light_look": self.scene["light_look"], "surroundings": self.scene["background"],
                "sun_height": self.scene["sun_elevation"], "cylinders": list(self.cylinders),
                "labels": [t for t, _p in self.labels], "hidden": sorted(self.hidden), "queue": len(self.queue),
                "client_view_lock": self.lock}

    def _below(self, name):
        out, todo = set(), [name]
        while todo:
            n = todo.pop()
            out.add(n)
            todo += [p["name"] for p in self._parts if p["parent"] == n and p["name"] not in out]
        return out

    def _moved_by(self, joint):
        """Every part a joint moves: its members with all below them, and what rides on it."""
        j = next(x for x in self.j if x["name"] == joint)
        out = set()
        for p in j["parts"]:
            out |= self._below(p)
        for k in self.j:
            if k["rides_on"] == joint:
                out |= self._moved_by(k["name"])
        if self.cylinders and self.cyl and set(j["parts"]) & set(self.cyl["drives"]):
            out.add(self.cyl["rod"])              # the cylinder keeps the rod on its pin
        return out

    def try_joint(self, joint, value):
        moved = self._moved_by(joint)
        left = sorted({t for p in moved for t in self.touches.get(p, ()) if t not in moved})
        j = next(x for x in self.j if x["name"] == joint)
        step = H._to_user(j["kind"], value)
        out = {"moved_mm": [round(step), 0, 0] if j["kind"] == "SLIDE" else [0, 0, round(40 * step)],
               "left_behind": left, "off_rail": None}
        if self.off_rail and self.off_rail["joint"] == joint and abs(step) > 1e-9:
            out["off_rail"] = {"part": self.off_rail["part"], "by_mm": self.off_rail["by_mm"]}
        return out

    def cylinder_stroke(self, barrel, rod, barrel_pin, rod_pin):
        if not self.cyl or rod != self.cyl["rod"]:
            return None
        j = next((x for x in self.j if set(x["parts"]) & set(self.cyl["drives"])), None)
        if j is None:
            return None
        return {"joint": j["name"], "low": math.radians(self.cyl["low_deg"]),
                "high": math.radians(self.cyl["high_deg"])}

    def find_function(self, words):
        from fresing_render.core import functions as F
        ws = [w.lower() for w in re.split(r"\W+", words) if len(w) > 2]
        rows = []
        for f in F.FUNCTIONS.values():
            text = f"{f.id} {f.title}".lower()
            n = sum(w in text for w in ws)
            if n:
                rows.append((-n, f.id, {"id": f.id, "title": f.title, "guide": f.guide}))
        return [r[2] for r in sorted(rows, key=lambda r: r[:2])]

    def guide_answer(self, question):
        from fresing_render.core import guide_source
        text = guide_source.text(REPO)
        ws = [w.lower() for w in re.split(r"\W+", question) if len(w) > 3]
        secs = re.split(r"\n(?=#{2,4} )", text)
        df = {w: sum(w in x.lower() for x in secs) or 1 for w in ws}    # a rare word counts more
        rows = []
        for sec in secs:
            head = sec.split("\n", 1)[0].lower()
            n = sum((3 * (w in head) + (w in sec.lower())) / df[w] for w in ws)
            if n:
                rows.append((-n, {"section": sec.split("\n", 1)[0].lstrip("# ").strip(), "text": sec[:1500]}))
        return [r[1] for r in sorted(rows, key=lambda r: r[0])]

    def pc_check_line(self, line):
        folder = os.path.join(REPO, "fresing_render", "pccheck", "lines")
        for fn in sorted(os.listdir(folder)):
            if fn.endswith(".py"):
                with open(os.path.join(folder, fn), encoding="utf-8") as f:
                    for m in re.finditer(r'@line\(\s*"([^"]+)",\s*"([^"]+)"', f.read()):
                        if line in (m.group(1), m.group(2)):
                            return {"id": m.group(1), "title": m.group(2)}
        return None

    def go_there(self, function_id):
        from fresing_render.core import functions as F
        f = F.FUNCTIONS.get(function_id)
        return None if f is None else {"opened": f.panel, "button": f.button or f.prop}

    def changes(self, state):
        return []

    def notes(self, state):
        return [n for n in self.notes_ if state in ("all", n["state"])]

    def note(self, note_id):
        return next((n for n in self.notes_ if n["id"] == note_id), None)

    def picture(self, camera="", animation="", seconds=None):
        return {"picture": "png", "width": 320, "of": camera or animation or "3D view"}

    # ---------------------------------------------------------------- Accept
    def apply(self, p):
        v, thing, fld = p["value"], p["thing"], p["field"]
        if fld == "":
            make = v["make"]
            if make == "joint":
                self.j.append({"name": thing, "kind": v["kind"], "parts": list(v["parts"]), "value": 0.0,
                               "rides_on": v["rides_on"], "limits": None})
            elif make == "cylinder":
                self.cylinders.append(thing)
            elif make == "camera":
                self.cameras.append(thing)
            elif make == "scene":
                self.scenes.append(thing)
            elif make == "animation":
                self.anims.append({"name": thing, "steps": [], "captions": False, "built": False})
            elif make == "step":
                a = next(a for a in self.anims if a["name"] == v["animation"])
                a["steps"].append({"label": thing, "joint": v["joint"], "to": v["to"]})
                a["built"] = False
            elif make == "label":
                self.labels.append((v["text"], v["part"]))
            elif make == "queue_job":
                self.queue.append((v["kind"], thing))
            else:
                raise AssertionError(f"unknown make {make}")
        elif fld in ("rot_min", "rot_max", "slide_min", "slide_max"):
            j = next(x for x in self.j if x["name"] == thing)
            lim = j["limits"] or [-math.inf, math.inf]
            lim[0 if fld.endswith("min") else 1] = v
            j["limits"] = lim
        elif fld == "parts":
            next(x for x in self.j if x["name"] == thing)["parts"].append(v)
        elif fld in ("light_look", "background", "sun_elevation"):
            self.scene[fld] = v
        elif fld == "fin_captions":
            next(a for a in self.anims if a["name"] == thing)["captions"] = v
        elif fld == "built":
            next(a for a in self.anims if a["name"] == thing)["built"] = v
        elif fld == "hide_render":
            self.hidden.add(thing)
        elif fld == "material":
            self.looks[thing] = v
        elif fld == "answer":
            pass
        else:
            raise AssertionError(f"unknown field {fld}")


def session(model="crane", *, ai_level=H.TEXT, client_view=False, with_joints=False, ask="test"):
    project = FakeProject(model, with_joints=with_joints)
    project.lock = client_view
    sink = H.MemorySink()
    return H.Session(project, sink, H.Run(ask, helper="mcp:test"), ai_level=ai_level, client_view=client_view)


def accept_all(s: H.Session, out: dict):
    """The user presses Accept on the card a call handed over (the replay's stand-in for the review's Accept)."""
    if "card" in out:
        for p in s.sink.cards[out["card"]]["proposals"]:
            s.project.apply(p)
        s.sink.accept(out["card"])


def expand(calls: list, sequences: dict) -> list:
    out = []
    for c in calls:
        if isinstance(c, str):
            out += expand(sequences[c], sequences)
        else:
            out.append(c)
    return out


def replay(req: dict, sequences: dict):
    """Runs one recorded conversation; returns (session, [(call, answer, problem or '')])."""
    s = session(req["model"], ai_level=req.get("ai_level", H.TEXT), client_view=req.get("client_view", False),
                with_joints=req.get("with_joints", False), ask=req["ask"])
    rows = []
    for tool, args, expect in expand(req["calls"], sequences):
        out = s.call(tool, args)
        said = json.dumps(out, ensure_ascii=False)
        problem = ""
        if expect == "ok":
            if "refused" in out or "card" in out:
                problem = f"expected an answer, got {said[:300]}"
        elif expect == "card":
            if "card" not in out or out.get("state") != "waiting for the user":
                problem = f"expected a card, got {said[:300]}"
        elif expect.startswith("refused:"):
            if "refused" not in out or expect[8:].lower() not in out["refused"].lower():
                problem = f"expected a refusal saying '{expect[8:]}', got {said[:300]}"
        elif expect.startswith("said:"):
            if "refused" in out or expect[5:].lower() not in said.lower():
                problem = f"expected the answer to say '{expect[5:]}', got {said[:300]}"
        else:
            problem = f"unknown expectation {expect!r}"
        accept_all(s, out)
        rows.append(((tool, args), out, problem))
    return s, rows
