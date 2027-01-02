"""The tools an AI gets to look at a real place and make it better (task 1021a), in the form of ``core/helper_tools.py`` (task 0774):
reading tools, and changing tools that hand the user a card and change nothing themselves. Pure Python. Hand-over note:
``tasks/1021/WORLD-API.md``.

Every change is rows of the layer (``core/world_edits.py``) and goes through the rules of the place before it becomes a card: a
refusal is one sentence and, where there is one, what would fit. A run has limits (``Limits``), said before it starts.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass

import numpy as np

from . import world_edits as WE
from . import world_looks as WLK
from .helper_tools import (AI_LEVELS, CHANGE, NO_AI, PICTURES, READ, TEXT, Gate, Refused, Run, Session, Tool, allowed, check_args, proposal,
                           refusal_for)
from .words import plural

SHOWN = 40                 # pieces listed at most by one reading tool
MANY = 200                 # pieces one change for many may reach
SEEN_FAR = 400.0           # m a view looks at most
SAME_CALLS = 3             # the same call this often is a loop
FLIPS = 4                  # one field of one piece changed this often in a run is going to and fro


@dataclass(frozen=True)
class Limits:
    """How far one run may go: ``changes`` rows, ``calls`` of any tool, ``pictures`` looked at, ``rounds`` of looking and changing."""
    changes: int = 200
    calls: int = 300
    pictures: int = 40
    rounds: int = 8

    def words(self) -> str:
        """What the user is told before a run starts."""
        return (f"At most {plural(self.changes, 'change')} in {plural(self.rounds, 'round')}, {plural(self.pictures, 'picture')} and "
                f"{plural(self.calls, 'question')} to the app; then it stops by itself. One click takes the whole run back.")


_S, _N = {"type": "string"}, {"type": "number"}
_PIECE = {"type": "string", "description": "a name from a reading tool, such as building/w12"}
_PIECES = {"type": "array", "items": {"type": "string"}, "description": "names from the reading tools"}
_KIND = {"type": "string", "enum": list(WE.KINDS)}
_WHY = {"type": "string", "description": "one short sentence: what you saw or why it is usual here"}
_SOURCE = {"type": "string", "enum": ["photo", "above", "usual", "asked"],
           "description": "photo = seen on a photo of this very piece, above = seen from above, usual = usual here, asked = the user said it"}
_SURE = {"type": "string", "enum": list(WE.SURE)}
_SAID = {"why": _WHY, "source": _SOURCE, "sure": _SURE}
_TELL = ["why", "source", "sure"]
_ROWS = {"type": "array", "items": {"type": "string"}, "description": "one row of letters per storey, the ground floor first, left to right as "
         "seen from outside: " + " ".join(f"{k}={w}" for k, w in WE.LETTERS.items())}
_LOOK = "'<family> <colour>', e.g. 'brick red', 'render_smooth #d9c9a0' (families: world_choices)"
_HOUSE = {"kind": _S, "style": _S, "storeys": {"type": "integer"}, "roof": _S, "pitch": {"type": "number", "description": "degrees"},
          "walls": {"type": "string", "description": _LOOK}, "roof_look": {"type": "string", "description": _LOOK},
          "year": {"type": "integer"}, "care": _S}


def _t(name, kind, description, props=None, required=(), level=TEXT):
    return Tool(name, kind, level, description, props or {}, tuple(required))


TOOLS = (
    # ---------------------------------------------------------------- read
    _t("world_summary", READ,
       "The place in the open project: where it is, its size, how many buildings, streets, woods and fields it has, the changes "
       "made so far, and what this run may still do. Call it first. x is metres east, y metres north of the middle."),
    _t("world_near", READ,
       "What stands near a point, the nearest first, each with its name, what it is, its values and whether each is known (from the "
       "map) or a guess of the app. kind narrows it to one kind.",
       {"x": _N, "y": _N, "radius": {"type": "number", "description": "metres, at most 400"}, "kind": _KIND}, ["x", "y", "radius"]),
    _t("world_along", READ,
       "What stands along a street, in order from its start, with the side and the metres along it. from_m / to_m: only that stretch.",
       {"street": _PIECE, "from_m": _N, "to_m": _N}, ["street"]),
    _t("world_in_view", READ,
       "What a camera sees: a place, the compass direction it looks to (0 = north, 90 = east) and its angle of view. Gives each building it "
       "sees with the names of the walls that face the camera and how much of the picture it fills. Use it beside a photo or a "
       "picture to know which house is which. Judge only the walls it names; the others are not in the picture.",
       {"x": _N, "y": _N, "direction": _N, "angle": {"type": "number", "description": "degrees across the picture, standard 60"}},
       ["x", "y", "direction"]),
    _t("world_piece", READ,
       "One piece in full: every value with 'known' or 'guess', its walls by name (the compass direction each looks to, its length, which "
       "one faces the street), its neighbours, the changes made to it.", {"piece": _PIECE}, ["piece"]),
    _t("world_choices", READ,
       "Which styles, kinds, roofs, looks, plants, things … there are for a field, and which fit a piece. Use only these.",
       {"field": {"type": "string", "enum": [f for f in WE.FIELDS if f not in WE.HAND_ONLY]}, "piece": _PIECE}, ["field"]),
    _t("world_look", READ,
       "A picture of the place as it stands now, from a point (x, y, height over the ground) towards a compass direction. "
       "Use above for a plan or fronts for a straight elevation. Choose 512 or 1024 pixels.",
       {"x": _N, "y": _N, "height": _N, "direction": _N, "angle": _N, "width": {"type": "integer", "description": "pixels, 256 … 1600"},
        "view": {"type": "string", "enum": ["street", "above", "fronts"]}},
       ["x", "y", "direction"], level=PICTURES),
    _t("world_check", READ,
       "What the app's own check of the place finds: things that stand in each other, doors that cannot be reached, holes. Call it after "
       "changes. Use piece and other for edits. A witness is only a check reference. If several pieces match, inspect them first."),
    _t("world_changes", READ,
       "The changes of this place and what became of each: laid, waiting on a card, covered by a later one or by the user's own, set aside "
       "(with the reason), taken back.",
       {"run": {"type": "string", "description": "only this run ('this' = yours)"}, "piece": _PIECE}),
    # ---------------------------------------------------------------- change
    _t("world_change_building", CHANGE,
       "Changes houses and plots (left and right from the street): setback, volume, drive, lawn, terrace, shed, boundary, path, parked, kind, style, storeys, roof, pitch, walls, roof_look, year, care. Give only what you "
       "saw or know to be usual, never everything. A photo shows one house: name that one. A count of window rows is a "
       "guess of the storeys, never a measured height.",
       {"pieces": _PIECES, **_HOUSE, **_SAID,
        "setback": {"type": "number", "description": "metres from map, positive back, -5 to 5"},
        "parked": {"type": "integer", "description": "0 to 6 cars in front, each costs one change"},
        **{k: {"type": "string", "enum": list(values)} for k, values in WE.world_plots.OPTIONS.items()}}, ["pieces", *_TELL]),
    _t("world_change_many", CHANGE,
       "The same change for all buildings (or fences) that fit: along a street, near a point, of a kind, or with a value now. One card. "
       "Use it for what is usual in a whole street, not for what one photo shows.",
       {"street": _PIECE, "x": _N, "y": _N, "radius": _N, "kind_now": {"type": "string", "description": "only buildings of this kind"},
        "only_guessed": {"type": "boolean", "description": "leave out buildings whose value the map knows (standard: yes)"}, **_HOUSE, **_SAID}, _TELL),
    _t("world_set_windows", CHANGE,
       "The windows and doors of one wall as rows of letters, or a shop front on it. wall: its name from world_piece or world_in_view. Only "
       "a wall you see; a blank side in the app says nothing about the real house.",
       {"piece": _PIECE, "wall": {"type": "string"}, "rows": _ROWS, "shop": {"type": "boolean"}, **_SAID}, ["piece", "wall", *_TELL]),
    _t("world_set_street", CHANGE,
       "A street's surface, its markings, or things along it (every so many metres, on the left, the right or both sides; every = 0 takes "
       "them away). Its way and width stay as in the map.",
       {"street": _PIECE, "surface": {"type": "string", "enum": list(WE.SURFACES)}, "markings": {"type": "string", "enum": list(WE.MARKINGS)},
        "thing": _S, "every": _N, "side": {"type": "string", "enum": ["both", "left", "right"]}, **_SAID}, ["street", *_TELL]),
    _t("world_set_ground", CHANGE,
       "What a yard, a field or another piece of ground is made of, and how worn it is (0 = new, 1 = worn out).",
       {"pieces": _PIECES, "ground": {"type": "string", "enum": list(WE.SLOT_KINDS)}, "wear": _N, **_SAID}, ["pieces", *_TELL]),
    _t("world_set_plants", CHANGE,
       "The plants of a wood, a garden area or another piece of ground: their kind, how high (m), how many (0 = none, 1 = a full wood).",
       {"pieces": _PIECES, "plants": {"type": "string", "enum": list(WE.PLANTS)}, "height": _N, "density": _N, **_SAID}, ["pieces", *_TELL]),
    _t("world_put", CHANGE,
       "Puts a thing somewhere (what: world_choices put), turned by turn degrees. Refused where it would stand in a street, a house, "
       "water or before a front door; the answer names the nearest free place.",
       {"what": _S, "x": _N, "y": _N, "turn": _N, **_SAID}, ["what", "x", "y", *_TELL]),
    _t("world_move", CHANGE, "Moves or turns a thing that was put there.",
       {"thing": _PIECE, "x": _N, "y": _N, "turn": _N, **_SAID}, ["thing", *_TELL]),
    _t("world_set_fence", CHANGE,
       "Changes a fence, hedge or wall (piece), or puts a new one along points [[x, y], …] with gates [[metres along it, width], …]. "
       "It crosses no street and no house, and has a gate where it crosses the way to a front door.",
       {"piece": _PIECE, "style": {"type": "string", "enum": list(WE.FENCE_STYLES)}, "height": _N,
        "points": {"type": "array", "items": {"type": "array", "items": _N}}, "gates": {"type": "array", "items": {"type": "array", "items": _N}},
        **_SAID}, _TELL),
    _t("world_take_away", CHANGE,
       "Takes away buildings, single trees, woods, fences or things that are not there in reality. Say in why how you know. Nothing is "
       "deleted from the map; the user can bring it back.", {"pieces": _PIECES, **_SAID}, ["pieces", *_TELL]),
    _t("world_make_again", CHANGE,
       "Makes a building or a whole area again with another number: the same kind of thing, other usual colours and details.",
       {"piece": _PIECE, "number": {"type": "integer"}, **_SAID}, ["piece", "number", *_TELL]),
    _t("world_take_back", CHANGE,
       "Proposes to take back changes an AI made: a run ('this' = yours), a piece, or single changes by their numbers. Never the user's own.",
       {"run": _S, "piece": _PIECE, "numbers": {"type": "array", "items": {"type": "integer"}}, "why": _WHY}, ["why"]),
)
BY_NAME = {t.name: t for t in TOOLS}

SYSTEM = """You look at a real place that the app made from a map, and make it more like the real one or more believable. You do not \
draw anything: you choose from the pieces, looks and numbers the app has (world_choices).
- Look first (world_summary, world_near, world_along, world_in_view), then change. Use only names a tool gave you.
- What you say is a guess: give source and sure honestly for every change. "known" values come from the map: leave them, unless a \
clear photo shows the map is old.
- A photo shows some walls of some houses. Change what you see; never the sides you do not see, and never the neighbours because of it.
- Work in rounds: change, look again, stop when it is good. After a refusal do what its sentence says, or leave it.
End with one or two sentences: what you changed, and what you could not tell."""


def offered(ai_level: str, client_view: bool, has_place: bool = True) -> list:
    """The tools an AI app is offered: none without a place in the project."""
    return [t for t in TOOLS if allowed(t, ai_level, client_view).ok] if has_place else []


def accept(layer: WE.Layer, proposals, run: str = "", about: dict | None = None) -> list:
    """The user said yes to a card: its rows go into the layer (or are taken back). ``proposals`` = the card's records, or those of them
    that were picked. Returns the numbers of the rows."""
    rows, back = [], []
    if not isinstance(proposals, (list, tuple)):
        raise WE.EditError("This card holds no changes to a place")
    for p in proposals:
        v = p.get("value") if isinstance(p, dict) else None
        make = v.get("make") if isinstance(v, dict) else None
        if make == "world_take_back" and isinstance(v.get("numbers"), list) and all(type(n) is int for n in v["numbers"]):
            back += v["numbers"]
        elif make == "world_edits" and isinstance(v.get("rows"), list):
            rows += [WE.read_row(r, stranger=True) for r in v["rows"]]
        else:
            raise WE.EditError("This card holds no changes to a place")
    # a card taken twice (two clicks, a repeated message) is one card
    same = lambda r: (run or r.run, r.piece, r.field, r.wall, repr(r.to), r.why)                # noqa: E731
    last = {r.key: r for r in layer.rows if not r.off} if rows else {}
    have = {(r.run, r.piece, r.field, r.wall, repr(r.to), r.why): r.no for r in last.values()}
    out = [have[same(r)] for r in rows if same(r) in have]
    rows = [r for r in rows if same(r) not in have]
    if rows:
        out += [r.no for r in layer.add(rows, run, about)]
    if back:
        out += [r.no for r in layer.take_back(nos=back, by="ai")]
    return out


def cost(book, r) -> int:
    """How many changes a row is: an area made again changes its houses too."""
    if r.field == "parked":
        return max(1, r.to)
    p = book.pieces.get(r.piece)
    if r.field != "number" or p is None or p.kind == "building":
        return 1
    return 1 + sum(WE._covers(p, q.at) for q in book.in_box(*p.bounds(), ("building",)))


def _known(source: str) -> str:
    return "known" if source in WE.KNOWN else "guess"


class WorldSession(Session):
    """One run of an AI on one place. ``look(x, y, height, direction, angle, width)`` -> a dict with the picture (1021b), ``check()`` -> the
    list of 1020a's check; ``rows_waiting`` = rows on cards the user has not answered yet, which later changes have to fit too."""

    def __init__(self, book: WE.Book, layer: WE.Layer, sink, run: Run, ai_level: str = TEXT, client_view: bool = False,
                 limits: Limits = Limits(), look=None, check=None, country: str = "", *, unresolved=(), written=None):
        super().__init__(None, sink, run, ai_level, client_view)
        self.book, self.layer, self.limits, self.look, self.check, self.country = book, layer, limits, look, check, country
        self.unresolved = list(unresolved)
        self.written = written
        self.used = {"changes": 0, "calls": 0, "pictures": 0, "rounds": 0}
        self.rows_waiting: list = []                       # (card, row)
        self._same: dict = {}
        self._flips: dict = {}
        self.guard = None  # optional local evidence check before making a card
        self._looked = True
        self._puts = 0                                     # things put so far, also on cards that were skipped

    # ---------------------------------------------------------------- the door
    def _call(self, name, args) -> dict:
        tool = BY_NAME.get(name) if isinstance(name, str) else None
        if tool is None and self.ai_level in AI_LEVELS and self.ai_level != NO_AI:
            raise Refused(refusal_for(name if isinstance(name, str) else "").replace("find_function finds where a function sits.",
                                                                                 "world_summary is the first."))
        gate = allowed(tool if tool is not None else TOOLS[0], self.ai_level, self.client_view)
        if not gate.ok:
            raise Refused(gate.why.replace("(model_summary, set_joint)", "(world_near, world_piece, world_check)"))
        if self.book is None or self.layer is None:
            raise Refused("There is no real place in this project.")
        if tool.kind == CHANGE and self.unresolved:
            raise Refused(f"{self.unresolved[0][1]}. Ask before replacing this place.")
        self.used["calls"] += 1
        if self.used["calls"] > self.limits.calls:
            raise Refused(f"This run has asked {plural(self.limits.calls, 'question')}, its limit: stop here and tell the user what is left.")
        try:
            err = check_args(tool.schema, args)
        except OverflowError:
            err = "a number is far too big"
        if err:
            raise Refused(f"{name}: {err}.")
        key = name + json.dumps(args, sort_keys=True, default=str)
        if tool.kind == CHANGE or name in ("world_near", "world_piece", "world_choices"):
            self._same[key] = self._same.get(key, 0) + 1
            if self._same[key] > SAME_CALLS:
                raise Refused(f"{name} was called {SAME_CALLS} times with exactly this already: the answer stays the same. Do something else, or stop.")
        if tool.kind == CHANGE and name != "world_take_back" and self._looked:
            if self.used["rounds"] >= self.limits.rounds:
                raise Refused(f"This run has looked and changed {plural(self.limits.rounds, 'time')}, its limit: stop here and tell the user what is left.")
            self._looked = False
            self.used["rounds"] += 1                       # looking again (a picture, the check) after changes starts a new round
        try:
            out = getattr(self, "t_" + name)(**args)
        except WE.EditError as e:
            raise Refused(f"{name}: {e}.") from None
        if name in ("world_look", "world_check"):
            self._looked = True
        return out

    # ---------------------------------------------------------------- what stands now
    def _waiting(self) -> list:
        """The rows on cards still open; those of a card that was answered are in the layer, or gone."""
        keep = []
        for card, r in self.rows_waiting:
            if str(self.sink.state(card).get("state", "")).startswith("waiting"):
                keep.append((card, r))
        self.rows_waiting = keep
        return [r for _c, r in keep]

    def _laid(self, extra=()) -> WE.Laid:
        """The layer with the cards still open and ``extra`` over it. Rows not accepted yet get their numbers here, after the layer's."""
        more = [*self._waiting(), *extra]
        for k, r in enumerate(more, self.layer.next):
            r.no = k
        return WE.lay(self.book, self.layer, more)

    def _put_name(self, kind: str) -> str:
        """A name for something new that no other card or row has: it keeps it when the card is accepted, in whatever order."""
        start = f"{kind}/{self._run}."
        used = [int(r.piece[len(start):]) for r in (*self.layer.rows, *(r for _c, r in self.rows_waiting))
                if r.field == "put" and r.piece.startswith(start) and r.piece[len(start):].isdigit()]
        self._puts = max([self._puts, *used]) + 1
        return f"{start}{self._puts}"

    def _piece(self, laid, name: str, kinds=None) -> WE.Piece:
        p = laid.piece(name) if isinstance(name, str) and len(name) < 100 else None
        if p is None:
            old = self.book.gone.get(name) if isinstance(name, str) else None
            raise Refused(f"There is no piece '{WE.text(name, 60)}'" + (": it is no longer in the map" if old else "") +
                          ": use the names world_near, world_along or world_in_view give – never guess one.")
        if kinds and p.kind not in kinds:
            raise Refused(f"{p.words} ({name}) is a {WE.KIND_WORDS[p.kind]}: this tool is for {' and '.join(WE.KIND_WORDS[k] for k in kinds)}.")
        return p

    def _brief(self, laid, p: WE.Piece) -> dict:
        v, ch = laid.values(p.name), laid.changed.get(p.name, {})
        said = {}
        for k, q in v.items():
            if k in ("eaves", "width", "height") and isinstance(q, (int, float)):
                w = f"{q:g} m"
            elif k in ("windows", "shop", "along", "at", "what"):
                continue
            else:
                w = WE.value_words("fence" if k == "style" and p.kind == "fence" else k, q) if q not in ("", None) else ""
            if w:
                said[k] = f"{w} ({'changed' if k in ch else _known(p.sources.get(k, 'guess'))})"
        out = {"name": p.name, "is": p.words, "x": round(p.at[0], 1), "y": round(p.at[1], 1), "values": said}
        if p.name in laid.gone:
            out["taken_away"] = True
        if p.street:
            out["street"] = p.street
        if p.alike:
            out["note"] = f"stands on the same place as {p.alike}: the two cannot be told apart"
        return out

    # ---------------------------------------------------------------- read
    def t_world_summary(self) -> dict:
        b, laid = self.book, self._laid()
        n = laid.count()
        x0, y0, x1, y1 = b.rect
        left = {k: max(getattr(self.limits, k) - self.used[k], 0) for k in ("changes", "calls", "pictures", "rounds")}
        return {"latitude": round(b.lat, 5), "longitude": round(b.lon, 5), "x": [x0, x1], "y": [y0, y1], "holds": WE.say(b),
                "streets": [{"name": p.name, "is": p.words, "length_m": round(p.size[0])} for p in
                            sorted((p for p in b if p.kind == "street"), key=lambda p: -p.size[0])[:SHOWN]],
                "changes": n, "waiting_cards": len({c for c, _r in self.rows_waiting}), "left_in_this_run": left,
                "limits": self.limits.words(), "notes": [w for _, w in self.unresolved] + b.notes[:10]}

    def t_world_near(self, x, y, radius, kind=None) -> dict:
        if not 0 < radius <= SEEN_FAR:
            raise Refused(f"world_near: radius is 1 … {SEEN_FAR:.0f} m.")
        laid = self._laid()
        got = self.book.near(x, y, radius, (kind,) if kind else None)
        out = [{**self._brief(laid, p), "metres": round(d, 1)} for d, p in got[:SHOWN]]
        for q in (*laid.things, *laid.fences):
            p = laid.piece(q.name)
            d = math.dist((x, y), p.at)
            if d <= radius and kind in (None, p.kind) and len(out) < SHOWN + 20 and not q.name.startswith("street/"):
                out.append({"name": q.name, "is": p.words, "x": round(p.at[0], 1), "y": round(p.at[1], 1), "metres": round(d, 1), "put_by": "a change"})
        res = {"pieces": out, "found": len(got)}
        if kind == "tree":
            res["plants"] = [{"name": n, "x": round(a, 1), "y": round(c, 1)} for n, a, c in self.book.plants_near(x, y, min(radius, 25.0))[:SHOWN]]
            res["note"] = "plants: the places of the painted woods and bushes; whether one grows there a picture shows"
        return res

    def t_world_along(self, street, from_m=0.0, to_m=1e6) -> dict:
        laid = self._laid()
        s = self._piece(laid, street, ("street",))
        got = [e for e in self.book.along(street, 45.0, ("building", "fence", "yard", "trees")) if from_m <= e[0] <= to_m
               and (e[3].kind != "building" or e[3].street == street)]
        return {"street": self._brief(laid, s), "length_m": round(s.size[0]), "found": len(got),
                "along": [{"at_m": round(a), "side": side, "metres_off": round(d, 1), **self._brief(laid, p)} for a, side, d, p in got[:SHOWN]],
                **({"next": f"from_m {got[SHOWN][0]:.0f}"} if len(got) > SHOWN else {})}

    def t_world_in_view(self, x, y, direction, angle=60.0) -> dict:
        if not 5 <= angle <= 170:
            raise Refused("world_in_view: angle is 5 … 170 degrees.")
        laid = self._laid()
        seen = in_view(self.book, x, y, direction, angle, laid.gone)
        out = []
        for name, share, walls, d in seen[:SHOWN]:
            p = self.book.pieces[name]
            out.append({**self._brief(laid, p), "metres": round(d, 1), "share_of_picture": round(share, 3),
                        "walls_seen": [{"wall": w, "looks": WE.compass(f), "windows": (laid.values(name).get("windows") or {}).get(w, "none known")}
                                       for w, f in walls]})
        return {"seen": out, "found": len(seen), "note": "left to right as in the picture; walls not named here are not in it"}

    def t_world_piece(self, piece) -> dict:
        laid = self._laid()
        p = self._piece(laid, piece)
        out = self._brief(laid, p)
        out["size_m"] = [round(q, 1) for q in p.size]
        if p.kind == "building":
            v = laid.values(piece)
            out["walls"] = [{"wall": n, "looks": WE.compass(f), "degrees": f, "length_m": round(math.dist(a, b), 1),
                             "faces_street": bool(p.front and p.front[0] == n), "windows": (v.get("windows") or {}).get(n, "none known"),
                             **({"stands_against": q.name} if (q := laid.rules.beside(p, (n, f, a, b))) is not None else {})}
                            for n, f, a, b in p.walls[:16]]
            out["neighbours"] = [{"name": q.name, "metres": round(d, 1)} for d, q in self.book.near(*p.at, 40.0, ("building",)) if q.name != piece][:6]
        out["changes"] = self._rows_said(laid, [r for r in laid.rows.values() if r.piece == piece])
        return out

    def t_world_choices(self, field, piece=None) -> dict:   # noqa: A002 - the schema's name
        laid = self._laid()
        p = None
        if piece:
            p = self._piece(laid, piece)
            p = WE.Piece(p.name, p.kind, p.words, values=laid.values(piece), refs=p.refs, size=p.size)
            if p.kind not in WE.FIELDS[field].kinds:
                raise Refused(f"A {WE.KIND_WORDS[p.kind]} has no '{WE.FIELDS[field].words}' to change.")
        got = WE.choices(field, p, laid.rules, self.country)
        out = {"field": field, "choices": [{"value": k, "is": w} for k, w in got]}
        if field in ("walls", "roof_look"):
            out["colours"] = [*WLK.COLOURS, "#rrggbb"]
        if not got:
            out["note"] = {"windows": "rows of letters", "gone": "world_take_away", "shop": "yes or no"}.get(field, "a number: the tool says its limits")
        return out

    def t_world_look(self, x, y, direction, height=1.7, angle=60.0, width=512, view="street") -> dict:
        if self.look is None:
            raise Refused("No picture of the place can be made here yet: go by world_in_view and world_near.")
        if self.used["pictures"] >= self.limits.pictures:
            raise Refused(f"This run has looked at {plural(self.limits.pictures, 'picture')}, its limit: go on without, or stop.")
        if not (256 <= width <= 1600 and 0.2 <= height <= 2000 and 5 <= angle <= 170):
            raise Refused("world_look: width is 256 … 1600 pixels, height 0.2 … 2000 m, angle 5 … 170 degrees.")
        x0, y0, x1, y1 = self.book.rect
        if not (x0 - 500 <= x <= x1 + 500 and y0 - 500 <= y <= y1 + 500):
            raise Refused("world_look: that point lies far outside the place.")
        self.used["pictures"] += 1
        return self.look(x, y, height, direction % 360, angle, int(width), *(() if view == "street" else (view,)))

    def _finding(self, laid, finding):
        from .world_check import Finding
        if not isinstance(finding, Finding):                # older text callbacks
            return finding

        def targets(key, point=()):
            if not key:
                return "", []
            names = self.book.check_names(key, point) or [key]
            names = [name for name in names if name not in laid.gone and (p := laid.piece(name)) is not None
                     and p.kind != "water" and len(name) < 100]
            return (names[0] if len(names) == 1 else "cannot be edited"), names

        piece, names = targets(finding.piece, finding.point)
        other, others = targets(finding.other)
        return {"code": finding.code, "what": finding.what, "severity": finding.severity, "mend": finding.mend,
                "point": list(map(float, finding.point)), "eye": list(map(float, finding.eye)),
                "direction": list(map(float, finding.direction)),
                "witness": finding.piece, "piece": piece, "pieces": names,
                "other_witness": finding.other, "other": other, "other_pieces": others}

    def t_world_check(self) -> dict:
        found = list(self.check()) if self.check is not None else []
        laid = self._laid()
        out = {"found": [self._finding(laid, f) for f in found[:SHOWN]], "count": len(found),
               "set_aside": [{"number": r.no, "change": WE.title(r), "why": w} for r, w in laid.aside[:SHOWN]]}
        if self.written is not None:
            out["not_confirmed"] = [{"number": no, "why": words} for no, words in list(self.written.reasons.items())[:SHOWN]]
        if self.check is None:
            out["note"] = "The check of the whole place is not in the app yet: only changes that could not be laid are listed."
        return out

    def _rows_said(self, laid, rows) -> list:
        waiting = {id(r): c for c, r in self.rows_waiting}
        return [{"number": r.no if id(r) not in waiting else 0, "change": WE.title(r, laid.piece(r.piece)), "from": WE.value_words(r.field, r.was) if r.was not in (None, "") else "",
                 "says": WE.source_words(r), "why": r.why, "by": "the user" if r.by == "hand" else r.run,
                 "state": "waiting on a card" if id(r) in waiting else laid.states[r.no].state if r.no in laid.states else "off",
                 **({"because": laid.states[r.no].words} if r.no in laid.states and laid.states[r.no].words else {})} for r in rows[:SHOWN]]

    def t_world_changes(self, run=None, piece=None) -> dict:
        laid = self._laid()
        run = self.run.id if run == "this" else run
        rows = [r for r in laid.rows.values() if (run is None or r.run == run) and (piece is None or r.piece == piece)]
        rows.sort(key=lambda r: -r.no)
        return {"changes": self._rows_said(laid, rows), "found": len(rows), "count": laid.count()}

    # ---------------------------------------------------------------- change
    def _offer(self, laid, wants, said: str, hint=None) -> dict:
        """Rows -> the rules -> one card. ``wants`` = [(piece, field, value, wall)]; a change that says what is there already is left out,
        one that cannot be is refused (a single one) or named beside the rest (many)."""
        why, source, sure = said
        why = WE.text(why)
        if not why:
            raise Refused("Say in 'why' what you saw, or why it is usual here.")
        rows, same = [], 0
        for piece, f, to, wall in wants:
            if f == "put":
                r = WE.make_row(self.book, laid, piece, f, to, why, source, sure, run=self._run)
            else:
                r = WE.make_row(self.book, laid, piece, f, to, why, source, sure, wall=wall, run=self._run)
                if r.was == r.to or f == "gone" and piece in laid.gone:
                    same += 1
                    continue
            rows.append(r)
        if not rows:
            raise Refused("That is how it is already: nothing to change.")
        if len(rows) > WE.CALL_MOST:
            raise Refused(f"These are {len(rows):,} changes: at most {WE.CALL_MOST} in one call. Take a smaller part (one street, a radius).")
        if self.guard:
            for row in rows:
                if why_not := self.guard(row):
                    raise Refused(f"{row.piece}: {why_not}")
        many = sum(cost(self.book, r) for r in rows)
        if self.used["changes"] + many > self.limits.changes:
            raise Refused(f"This run may still make {plural(max(self.limits.changes - self.used['changes'], 0), 'change')} of {self.limits.changes}, and these are "
                          f"{many}{' (every house of an area counts, as does each parked car)' if many > len(rows) else ''}: take the most important ones, or stop and tell the user.")
        for r in rows:
            k = (r.piece, r.field, r.wall)
            if self._flips.get(k, 0) >= FLIPS and r.field != "put":
                raise Refused(f"The {WE.FIELDS[r.field].words} of {r.piece} was changed {FLIPS} times in this run already: leave it as it is.")
        trial = self._laid(rows)
        good, bad, hand = [], [], []
        for r in rows:
            s = trial.states[r.no]
            (good if s.state == "laid" else hand if s.state == "covered" and "yourself" in s.words else bad).append((r, s.words))
        if hand and not good and not bad:
            raise Refused(f"The user set this by hand ({WE.title(hand[0][0], laid.piece(hand[0][0].piece))} would not show): leave it, or ask the user.")
        if bad and (not good or len(rows) == 1):
            r, w = bad[0]
            raise Refused(f"{w}." + (hint(r) if hint is not None else ""))
        good = [r for r, _w in good]
        if not good:
            raise Refused("None of these changes would show.")
        for r in good:
            k = (r.piece, r.field, r.wall)
            self._flips[k] = self._flips.get(k, 0) + 1
        props = [proposal(WE.title(r, trial.piece(r.piece)), r.piece, r.field, {"make": "world_edits", "rows": [r.to_data()]},
                          f"{WE.source_words(r)}: {r.why}") for r in good]
        self.used["changes"] += sum(cost(self.book, r) for r in good)
        notes = [f"left out: {w}" for _r, w in bad[:6]] + ([f"… and {len(bad) - 6} more"] if len(bad) > 6 else [])
        if hand:
            notes.append(f"left out: {plural(len(hand), 'change')} to what the user set by hand")
        if same:
            notes.append(f"{plural(same, 'change')} left out: it is like that already")
        out = self._propose(props, f"Proposed {plural(len(props), 'change')}: {props[0]['title']}" + (f" and {len(props) - 1} more" if len(props) > 1 else "") + ".", notes)
        self.rows_waiting += [(out["card"], r) for r in good]
        out["proposed"] = out["proposed"][:SHOWN]
        out["cost"] = sum(cost(self.book, r) for r in good)
        out["left_in_this_run"] = self.limits.changes - self.used["changes"]
        return out

    @property
    def _run(self) -> str:
        return self.run.id if WE._RUN.fullmatch(self.run.id) and self.run.id != "hand" else "run"

    def _now(self) -> WE.Laid:
        return self._laid()

    @staticmethod
    def _fields(v: dict) -> dict:
        out = {k: q for k, q in v.items() if q is not None}
        if not out:
            raise Refused("Say what to change: give at least one value.")
        return out

    def _names(self, laid, pieces, kinds) -> list:
        if not pieces:
            raise Refused("Name at least one piece.")
        for n in pieces:
            self._piece(laid, n, kinds)
        return list(dict.fromkeys(pieces))

    def t_world_change_building(self, pieces, why, source, sure, **v) -> dict:
        v, laid = self._fields(v), self._now()
        names = self._names(laid, pieces, ("building",))
        if source == "photo" and len(names) > 6:
            raise Refused("One photo does not show so many houses clearly: name the few you see, or say 'usual' for the whole street.")
        return self._offer(laid, [(n, f, to, "") for n in names for f, to in v.items()], (why, source, sure))

    def t_world_change_many(self, why, source, sure, street=None, x=None, y=None, radius=None, kind_now=None, only_guessed=True, **v) -> dict:
        v, laid = self._fields(v), self._now()
        if source == "photo":
            raise Refused("A photo shows single houses: use world_change_building for those; for many say 'usual' or 'above'.")
        near = [q for q in (x, y, radius) if q is not None]
        if near and len(near) < 3 or not near and street is None:
            raise Refused("Say which ones: a street, or x, y and radius.")
        if near and not 0 < radius <= SEEN_FAR:
            raise Refused(f"radius is 1 … {SEEN_FAR:.0f} m.")
        got = [p for _d, p in self.book.near(x, y, radius, ("building",))] if near else [p for p in self.book if p.kind == "building"]
        if street is not None:
            self._piece(laid, street, ("street",))
            got = [p for p in got if p.street == street]
        got = [p for p in got if p.name not in laid.gone and (kind_now is None or laid.values(p.name).get("kind") == kind_now)]
        wants = [(p.name, f, to, "") for p in got for f, to in v.items() if not only_guessed or _known(p.sources.get(f, "guess")) == "guess"]
        seen = {(r.piece, r.field) for r in (*self.layer.rows, *self._waiting()) if not r.off and r.source in ("photo", "asked", "hand")}
        wants = [w for w in wants if w[:2] not in seen]     # what one photo showed, or the user asked for, is better than the usual
        if not wants:
            raise Refused("No building fits that" + (": what is there the map knows (only_guessed false changes it all the same)." if got else "."))
        if len(got) > MANY:
            raise Refused(f"These are {len(got)} buildings: at most {MANY} at once. Take a street or a smaller radius.")
        return self._offer(laid, wants, (why, source, sure))

    def t_world_set_windows(self, piece, wall, why, source, sure, rows=None, shop=None) -> dict:
        laid = self._now()
        p = self._piece(laid, piece, ("building",))
        if wall not in [w[0] for w in p.walls]:
            raise Refused(f"{p.words} ({piece}) has no wall '{WE.text(wall, 20)}': {WE.walls_words(p)}.")
        if source == "above":
            raise Refused("From above no windows can be seen: say 'photo' for what a photo shows, or 'usual'.")
        v = self._fields({"windows": rows, "shop": shop})
        return self._offer(laid, [(piece, f, to, wall) for f, to in v.items()], (why, source, sure))

    def t_world_set_street(self, street, why, source, sure, surface=None, markings=None, thing=None, every=None, side="both") -> dict:
        laid = self._now()
        p = self._piece(laid, street, ("street",))
        if markings is not None and not p.refs.get("lines", True):
            raise Refused("This road has no separate markings to change. Its surface carries the lines.")
        if (thing is None) != (every is None):
            raise Refused("Things along a street need both: thing (world_choices along) and every (metres between them, 0 = none).")
        v = self._fields({"surface": surface, "markings": markings,
                          "along": {"thing": thing, "every": every, "side": side} if thing is not None else None})
        return self._offer(laid, [(street, f, to, "") for f, to in v.items()], (why, source, sure))

    def t_world_set_ground(self, pieces, why, source, sure, ground=None, wear=None) -> dict:
        v, laid = self._fields({"ground": ground, "wear": wear}), self._now()
        names = self._names(laid, pieces, ("yard", "ground") if wear is not None else ("yard", "ground", "trees"))
        return self._offer(laid, [(n, f, to, "") for n in names for f, to in v.items()], (why, source, sure))

    def t_world_set_plants(self, pieces, why, source, sure, plants=None, height=None, density=None) -> dict:
        v, laid = self._fields({"plants": plants, "height": height, "density": density}), self._now()
        names = self._names(laid, pieces, ("trees", "ground", "yard", "tree"))
        return self._offer(laid, [(n, f, to, "") for n in names for f, to in v.items()], (why, source, sure))

    def t_world_put(self, what, x, y, why, source, sure, turn=0.0) -> dict:
        laid = self._now()
        return self._offer(laid, [(self._put_name("thing"), "put", {"what": what, "x": x, "y": y, "turn": turn % 360}, "")],
                           (why, source, sure), lambda r: self._free(laid, r.to["what"], x, y, turn))

    @staticmethod
    def _free(laid, what, x, y, turn, ignore=()) -> str:
        q = laid.rules.free_near(what, x, y, turn, ignore=ignore)
        return f" Free near there: ({q[0]:g}, {q[1]:g})." if q is not None else " There is no free place within 25 m."

    def t_world_move(self, thing, why, source, sure, x=None, y=None, turn=None) -> dict:
        laid = self._now()
        p = self._piece(laid, thing, ("thing",))
        if (x is None) != (y is None):
            raise Refused("A new place needs both x and y.")
        v = self._fields({"at": [x, y] if x is not None else None, "turn": turn % 360 if turn is not None else None})
        at = v.get("at", list(p.at))
        return self._offer(laid, [(thing, f, to, "") for f, to in v.items()], (why, source, sure),
                           lambda r: self._free(laid, p.values["what"], at[0], at[1], v.get("turn", p.values["turn"]), (thing,)))

    def t_world_set_fence(self, why, source, sure, piece=None, style=None, height=None, points=None, gates=None) -> dict:
        laid = self._now()
        if (piece is None) == (points is None):
            raise Refused("Give either piece (a fence that is there) or points (a new one).")
        if piece is not None:
            self._piece(laid, piece, ("fence",))
            if gates is not None:
                raise Refused("Gates are given with the points of a new fence.")
            v = self._fields({"fence": style, "height": height})
            return self._offer(laid, [(piece, f, to, "") for f, to in v.items()], (why, source, sure))
        if style is None:
            raise Refused(f"A new fence needs a style: {', '.join(WE.FENCE_STYLES)}.")
        to = {"style": style, "points": points, "gates": gates or [], **({"height": height} if height is not None else {})}
        return self._offer(laid, [(self._put_name("fence"), "put", to, "")], (why, source, sure))

    def t_world_take_away(self, pieces, why, source, sure) -> dict:
        laid = self._now()
        names = self._names(laid, pieces, ("building", "tree", "trees", "fence", "thing"))
        return self._offer(laid, [(n, "gone", True, "") for n in names], (why, source, sure))

    def t_world_make_again(self, piece, number, why, source, sure) -> dict:
        laid = self._now()
        self._piece(laid, piece, ("building", "trees", "yard", "ground"))
        return self._offer(laid, [(piece, "number", number, "")], (why, source, sure))

    def t_world_take_back(self, why, run=None, piece=None, numbers=None) -> dict:
        if run is None and piece is None and numbers is None:
            raise Refused("Say what to take back: a run ('this' = yours), a piece or the numbers of changes (world_changes).")
        run = self.run.id if run == "this" else run
        rows = [r for r in self.layer.rows if not r.off and (run is None or r.run == run) and (piece is None or r.piece == piece)
                and (numbers is None or r.no in numbers)]
        mine = [r for r in rows if r.by == "ai"]
        if not mine:
            raise Refused("These are the user's own changes: only the user takes them back." if rows else "There is no change like that to take back (world_changes lists them).")
        if self.used["changes"] + len(mine) > self.limits.changes:
            raise Refused("Taking those changes back would exceed the limit of this run.")
        self.used["changes"] += len(mine)
        what = f"{plural(len(mine), 'change')}" + (f" of run {run}" if run else "")
        return self._propose([proposal(f"Take back {what}", piece or "the place", "world_edits",
                                       {"make": "world_take_back", "numbers": [r.no for r in mine]}, WE.text(why) or "asked for")],
                             f"Proposed to take back {what}.")


# --------------------------------------------------------------------------------------------------- what a camera sees

def in_view(book: WE.Book, x: float, y: float, direction: float, angle: float, gone=(), far: float = SEEN_FAR) -> list:
    """The buildings a camera at (``x``, ``y``) sees: [(name, its share of the picture's width, [(wall, degrees)], metres)], left to
    right. In plan: a house behind another one is not seen (a tower over a low roof would be)."""
    n = max(int(angle * 4), 40)
    rays = np.radians(direction - angle / 2 + (np.arange(n) + 0.5) * angle / n)
    dx, dy = np.sin(rays), np.cos(rays)
    best = np.full(n, far)
    who = np.full(n, -1)
    walls, A, B = [], [], []
    for p in book.in_box(x - far, y - far, x + far, y + far, ("building",)):
        if p.name in gone or book.distance(p, x, y) == 0.0:
            continue
        sides = p.walls or [("", 0, tuple(a), tuple(b)) for a, b in zip(*p.segments())]
        for w, f, a, b in sides:
            if w and math.sin(math.radians(f)) * (x - a[0]) + math.cos(math.radians(f)) * (y - a[1]) <= 0:
                continue                                   # it looks away
            walls.append((p.name, w, f))
            A.append(a)
            B.append(b)
    if not walls:
        return []
    A, D = np.array(A, float) - (x, y), np.array(B, float) - np.array(A, float)
    for k in range(len(walls)):
        cross = dx * D[k, 1] - dy * D[k, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            s = (A[k, 0] * D[k, 1] - A[k, 1] * D[k, 0]) / cross
            u = (A[k, 0] * dy - A[k, 1] * dx) / cross
        hit = np.isfinite(s) & (s > 0.05) & (u >= 0) & (u <= 1) & (s < best)
        best[hit], who[hit] = s[hit], k
    seen: dict = {}
    for r in range(n):
        if who[r] >= 0:
            name, w, f = walls[who[r]]
            e = seen.setdefault(name, [0, {}, far])
            e[0] += 1
            e[1][w] = e[1].get(w, 0) + 1
            e[2] = min(e[2], float(best[r]))
            e[1].setdefault("", 0)
    faces = {(name, w): f for name, w, f in walls}
    return [(name, c / n, [(w, faces[name, w]) for w, m in ws.items() if w and m >= 2 or w and len(ws) == 2], d) for name, (c, ws, d) in seen.items()]


__all__ = ["Limits", "TOOLS", "BY_NAME", "SYSTEM", "WorldSession", "offered", "accept", "in_view", "Gate", "Run"]
