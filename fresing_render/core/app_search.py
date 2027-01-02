"""One search inside the app (task 0537c): functions, the guide's sections and the lessons' steps – plain Python, no
Blender. It finds with the guide's own rules: ``core/guide_search.py`` (task 0537a) as it is, no second matcher.

    idx = Index(sections, functions=F.FUNCTIONS.values(), lessons=[LessonStep(...), …])
    for row in idx.find("turntabel"):
        row.kind, row.title, row.where, row.line, row.fid, row.guide, row.lesson, row.tour

**How a search goes:**

* **The guide's sections** are searched exactly as the guide's page searches them (``guide_search.Search`` over the
  shipped index, the own words list ``docs/SEARCH-WORDS.md`` already in it): the same rows in the same order, typo help
  only when exact finds little.
* **A section that explains a function becomes that function's row** (Go there · Show me · Guide): the function list
  names each function's section (``Function.guide``). Where one section explains several functions, the ones whose title
  holds a typed word are shown (at most ``PER_SECTION``), else the first one. A section that explains no function
  stays a **Guide** row.
* **The lessons' steps** are searched with the same rules over their own entries (the step's title, the function it
  teaches, what its card says).
* The rows come **grouped: Functions first, then Guide, then Lessons**, each group in the order found – the Guide group
  first when the guide's own first answer explains no function; a row far below its group's best one (less than
  ``KEEP`` % of its points) stays out; at most ``LIMIT`` rows.

Nothing here reads the project: an index is made once per app session (``Index``) and a search is a few ms.
A row never shows an internal name (an id, a class name): titles, places as the side panel shows them, guide paths.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import guide_search as GS

LIMIT = 20                     # rows shown at most
PER_SECTION = 2                # functions shown for one section of the guide
LESSONS_MAX = 4                # lesson rows at most
KEEP = 25                      # % of the best row's points a row needs to be shown (weak text-only hits stay out)
FIND = 40                      # rows asked of the guide's search before they are grouped

KINDS = ("function", "guide", "lesson")
GROUP_TITLES = {"function": "Functions", "guide": "User guide", "lesson": "Lessons"}


@dataclass
class LessonStep:
    """One step of a lesson, as the index needs it (the Blender side makes these from ``blender/lesson.LESSONS``)."""
    lesson: str                # the lesson's id
    lesson_title: str
    number: int                # 1-based
    count: int                 # steps in the lesson
    title: str
    function: str              # the function id the step teaches
    say: str = ""


@dataclass
class Row:
    kind: str                  # "function" | "guide" | "lesson"
    title: str
    where: str                 # "Side panel: 5 Scene & Render > Turntable", "Guide: … › …", "Lesson …, step 3 of 9"
    line: str = ""             # one line of the guide's text round the first typed word
    fid: str = ""              # the function (Go there; its lesson / tour stop for Show me)
    guide: str = ""            # the guide's anchor (Guide)
    lesson: str = ""           # "crane:3": the lesson and its step (Show me)
    tour: str = ""             # the Learning hub's first stop that shows it (Show me when no lesson)
    score: int = 0
    typo: bool = False
    partial: bool = False
    close: list = field(default_factory=list)
    order: int = 0             # its place in the guide's own results (0 = first)

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.fid or self.guide or self.lesson}:{self.lesson}"


SETTINGS_PAGES = {
    "help.units": ("Units", "units"),
    "help.units_org": ("Units", "units"),
    "settings.look": ("Look", "colours"),
    "settings.keys": ("Keys", "keys"),
}


def place_of(f, menus: dict | None = None) -> str:
    """Where a function sits, in the words the app shows: "Side panel: 4 Motion > Joints" or "Fresing menu (top bar)"."""
    from . import functions as F
    from . import places
    menus = F.MENUS if menus is None else menus
    if f.id in SETTINGS_PAGES:
        return "Fresing > Settings… > " + SETTINGS_PAGES[f.id][0]
    if f.panel in menus:
        return menus[f.panel]
    try:
        return "Side panel: " + places.where(f.panel)
    except KeyError:
        return "Side panel"


def _function_entry(f) -> dict:
    return {"id": f.id, "l": 3, "t": f.title, "p": "", "k": f.short or "", "o": "", "x": ""}


class Index:
    """The app's search index: made once, searched many times (no Blender, no project)."""

    def __init__(self, sections: list, functions=(), lessons=(), menus: dict | None = None):
        self.sections = [dict(e) for e in sections]
        self.guide = GS.Search(self.sections)
        self.alias = {e["id"]: e["alias"] for e in self.sections if "alias" in e}
        self.by_id = {e["id"]: e for e in self.sections if "alias" not in e}
        self.functions = list(functions)
        self.by_section: dict = {}
        self.orphans = []                                    # functions whose section the shipped guide lacks
        for f in self.functions:
            sec = self.alias.get(f.guide, f.guide)
            if sec in self.by_id:
                self.by_section.setdefault(sec, []).append(f)
            else:
                self.orphans.append(f)
        # functions whose section is missing (a developer checkout without the built guide): their own titles
        own = [_function_entry(f) for f in self.orphans]
        self.fn_search = GS.Search(own) if own else None
        self.places = {f.id: place_of(f, menus) for f in self.functions}
        self.steps = list(lessons)
        fn_title = {f.id: f.title for f in self.functions}
        les = [{"id": f"{s.lesson}:{s.number}", "l": 4, "t": s.title, "p": s.lesson_title,
                "k": fn_title.get(s.function, ""), "o": "", "x": s.say} for s in self.steps]
        self.lesson_search = GS.Search(les) if les else None

    # ------------------------------------------------------------------------------------------------ the rows

    def _fn_row(self, f, r, order: int = 0) -> Row:
        tour = f.tour[0] if f.tour else ""
        return Row("function", f.title, self.places.get(f.id, ""), line=r.line if r is not None else "", fid=f.id,
                   guide=f.guide, lesson=f.lesson, tour=tour, score=r.score if r is not None else 0,
                   typo=bool(r and r.typo), partial=bool(r and r.partial), close=list(r.close) if r else [],
                   order=order)

    def _chosen(self, fns: list, typed: list) -> list:
        """The functions of one section to show: those whose title holds a typed word (best first), else the first."""
        def hits(f):
            ws = GS.words(f.title + " " + (f.short or ""))
            return sum(1 for q in typed if any(w == q or (len(q) >= GS.START_MIN and w.startswith(q))
                                               or (len(q) >= GS.TYPO_MIN and GS.near(q, w)) for w in ws))
        scored = [(hits(f), n, f) for n, f in enumerate(fns)]
        good = [f for h, _n, f in sorted(scored, key=lambda x: (-x[0], x[1])) if h]
        return (good or fns[:1])[:PER_SECTION]

    def find(self, text: str, limit: int = LIMIT) -> list:
        typed = []
        for q in GS.words(text):
            if q not in typed:
                typed.append(q)
        if not typed:
            return []
        fn_rows, guide_rows, lesson_rows = [], [], []
        seen = set()
        for n, r in enumerate(self.guide.find(text, FIND)):
            fns = self.by_section.get(r.id, [])
            if not fns:
                guide_rows.append(Row("guide", r.title, "Guide: " + (r.path + " › " if r.path else "") + r.title,
                                      line=r.line, guide=r.id, score=r.score, typo=r.typo, partial=r.partial,
                                      close=list(r.close), order=n))
                continue
            for f in self._chosen(fns, typed):
                if f.id not in seen:
                    seen.add(f.id)
                    fn_rows.append(self._fn_row(f, r, n))
        if self.fn_search is not None:
            by_id = {f.id: f for f in self.orphans}
            for r in self.fn_search.find(text, FIND):
                if r.id not in seen:
                    seen.add(r.id)
                    fn_rows.append(self._fn_row(by_id[r.id], r, FIND + len(fn_rows)))
        if self.lesson_search is not None:
            steps = {f"{s.lesson}:{s.number}": s for s in self.steps}
            for r in self.lesson_search.find(text, LESSONS_MAX):
                s = steps[r.id]
                lesson_rows.append(Row("lesson", s.title, f"Lesson “{s.lesson_title}”, step {s.number} of {s.count}",
                                       line=r.line, fid=s.function, guide=self._guide_of(s.function),
                                       lesson=r.id, score=r.score, typo=r.typo, partial=r.partial,
                                       close=list(r.close)))
        whole = any(not r.partial for r in fn_rows + guide_rows + lesson_rows)

        def kept(grp):
            best = max((r.score for r in grp if not r.partial), default=0)
            return [r for r in grp if not (whole and r.partial)                 # half-matches stay out
                    and not (best and r.score * 100 < best * KEEP)]             # far below its group's best
        fn_rows, guide_rows, lesson_rows = kept(fn_rows), kept(guide_rows), kept(lesson_rows)
        room = max(0, limit - len(lesson_rows))                 # the lessons keep their few rows at the end
        out = [r for grp in self._order(fn_rows, guide_rows, []) for r in grp][:room]
        return (out + lesson_rows)[:limit]

    @staticmethod
    def _order(fn_rows: list, guide_rows: list, lesson_rows: list) -> list:
        """The groups in the order shown: Functions, Guide, Lessons – but when the guide's own first answer is a section
        that explains no function ("Where are my renders?"), the Guide group comes first: the first row is always the
        guide's own first answer."""
        first = guide_rows[0] if guide_rows else None
        guide_first = first is not None and (not fn_rows or first.score > fn_rows[0].score
                                             or (first.score == fn_rows[0].score and first.order < fn_rows[0].order))
        return [guide_rows, fn_rows, lesson_rows] if guide_first else [fn_rows, guide_rows, lesson_rows]

    def _guide_of(self, fid: str) -> str:
        f = next((f for f in self.functions if f.id == fid), None)
        return f.guide if f is not None else ""


def groups(rows: list) -> list:
    """[(group title, rows)] in the order the rows come (a group without rows is left out)."""
    order = []
    for r in rows:
        if r.kind not in order:
            order.append(r.kind)
    return [(GROUP_TITLES[k], [r for r in rows if r.kind == k]) for k in order]
