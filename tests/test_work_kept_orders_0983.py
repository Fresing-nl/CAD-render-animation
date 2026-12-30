"""Task 0983: edit, save, back up, restore, crash, recover and update in random orders, two users on the same two projects.
After every step the newest work of each project is on disk and opens.

Each user is the app in a program of its own (``orders_user_0983.py``); a crash is that program killed (or made to forget
everything, which is quicker). Every version of
the work has a mark (the scene's name, "A 0012 anna"), so a file says whose work it holds and which is newer. Checked after
every step:

- each project's file opens and holds work of that project, never of the other one;
- the work written last for each project (saved, backed up, autosaved) is in a file that opens;
- a step that changed a project's file left what was in it somewhere, unless the same user saved newer work over it;
- Recover Last Session and the question at the start open the work this user wrote last before the crash, when it is newer
  than the project (after Quit: the work as it was);
- a step that opened something else in a window left that window's unsaved work in a file (the app's own steps do).

A short set runs here; ``FRESING_ORDERS=200 FRESING_ORDERS_PART=0/4`` runs a quarter of 200 (four side by side)."""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import time

import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.core import blend_file  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ORDERS = int(os.environ.get("FRESING_ORDERS", "4"))
PART, PARTS = (int(x) for x in os.environ.get("FRESING_ORDERS_PART", "0/1").split("/"))
FIRST = int(os.environ.get("FRESING_ORDERS_FIRST", "0"))
STEPS = 32
LOOSE = "Loose"                             # work never saved: a project without a file, one per user
_SEEN: dict = {}


def mark_of(path: str) -> str:
    """The mark in a file ('' = it does not open): Blender reads its list of scenes, nothing is loaded."""
    try:
        st = os.stat(path)
    except OSError:
        return ""
    key = (path, st.st_mtime_ns, st.st_size)
    if key not in _SEEN:
        _SEEN[key] = ""
        if not blend_file.problem(path):
            try:
                with bpy.data.libraries.load(path) as (src, _dst):
                    _SEEN[key] = src.scenes[0] if src.scenes else ""
            except (OSError, RuntimeError):
                pass
    return _SEEN[key]


class User:
    def __init__(self, name, cache):
        self.name, self.cache, self.home, self.pid = name, cache, "", 0
        self.program()

    def program(self):
        self.proc = subprocess.Popen([sys.executable, os.path.join(HERE, "orders_user_0983.py"), self.name, self.cache],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, encoding="utf-8")
        self.now: dict = {}

    def ready(self):
        if not self.now:
            self.now = json.loads(self.proc.stdout.readline())

    def moves_in(self, place):
        """A new order: this user's PC with nothing on it yet."""
        self.home, self.dirty, self.best = str(place / self.name), False, ""
        self.mine: set = set()              # the marks this user wrote or opened
        self.start()

    def start(self):
        self.pid += 1
        self("start", [self.home, self.pid if self.name == "anna" else 1000 + self.pid])

    def send(self, what, arg=None):
        self.ready()
        self.proc.stdin.write(json.dumps([what, arg]) + "\n")
        self.proc.stdin.flush()

    def __call__(self, what, arg=None) -> dict:
        self.send(what, arg)
        return self.answer(what)

    def answer(self, what) -> dict:
        line = self.proc.stdout.readline()
        assert line, f"{self.name}: the app stopped at {what}"
        self.now = json.loads(line)
        return self.now

    def crash(self, killed: bool):
        alive = os.path.join(os.path.dirname(self.home), "alive", str(self.now["pid"]))
        if killed:
            self.close()
            self.program()
        os.remove(alive)

    def close(self):
        self.proc.kill()
        self.proc.wait()
        self.proc.stdin.close()
        self.proc.stdout.close()


class World:
    def __init__(self, place, seed, users):
        self.place, self.rnd, self.n, self.said = place, random.Random(seed), 0, [f"order {seed}"]
        os.makedirs(place / "share" / "job")
        self.projects = {k: str(place / "share" / "job" / f"{k}.blend") for k in ("Crane é", "Rig")}
        self.users = users
        for u in users:
            u.moves_in(place)
        self.last: dict = {}                # project: the mark of the work written last

    def mark(self, project: str, user) -> str:
        self.n += 1
        return f"{project} {self.n:04d} {user.name}"

    def files(self) -> dict:
        out = {}
        for d, _dirs, names in os.walk(self.place):
            for n in names:
                if ".blend" in n and not n.endswith(".inuse"):
                    p = os.path.join(d, n)
                    out[p] = mark_of(p)
        return out

    def name_of(self, mark: str) -> str:
        return next((n for n in list(self.projects) + [f"{LOOSE} {u.name}" for u in self.users]
                     if mark.startswith(n)), "")

    def fail(self, why: str):
        raise AssertionError(why + "\n" + "\n".join(self.said))

    def check(self, before: dict, user, was: dict, what: str):
        now = self.files()
        there = set(now.values())
        for name, path in self.projects.items():
            if path not in before and path not in now:
                continue
            m = now.get(path, "")
            if not m:
                self.fail(f"{name}: its file does not open or is gone")
            if not m.startswith(name):
                self.fail(f"{name}: its file holds {m!r}")
            old = before.get(path, "")
            if old and old != m and old not in there:
                newer_over_own = what in ("save", "save as") and old in user.mine
                if not newer_over_own:
                    self.fail(f"{name}: {old!r} was in the project and is in no file any more")
            if self.last.get(name) and self.last[name] not in there:
                self.fail(f"{name}: the work written last ({self.last[name]!r}) is in no file any more")
        for name, m in self.last.items():
            if name not in self.projects and m not in there:
                self.fail(f"{name}: the work written last ({m!r}) is in no file any more")
        if what in ("restore", "recover", "question", "update") and "refused" not in user.now:
            mem = was.get("mark", "")
            if was.get("dirty") and mem not in there and mem != user.now["mark"]:
                self.fail(f"the unsaved work {mem!r} is in no file any more")


def wrote(w, u, mark):
    w.last[w.name_of(mark)] = mark
    u.mine.add(mark)
    u.best = mark


def play(w: World):
    rnd = w.rnd
    first = list(zip(w.projects.items(), w.users))            # each user makes one of the two projects
    marks = [w.mark(name, u) for (name, _path), u in first]
    for ((_name, path), u), m in zip(first, marks):
        u.send("new", [path, m])
    for (_p, u), m in zip(first, marks):
        got = u.answer("new")
        assert "refused" not in got, got
        wrote(w, u, m)
        u.dirty = False
    for _k in range(STEPS):
        u = rnd.choice(w.users)
        what = rnd.choices(["edit", "save", "backup", "restore", "autosave", "crash", "quit", "open", "update", "stale",
                            "save dies", "new"], [14, 6, 6, 5, 6, 3, 1, 3, 3, 1, 1, 1])[0]
        before, was = w.files(), dict(u.now, dirty=u.dirty)
        name = w.name_of(was["mark"])
        arg = None
        if what == "edit":
            if not name:
                what = "new"                # nothing is open: new work, not saved yet
            else:
                arg = w.mark(name, u)
        if what == "new":
            if u.dirty:
                continue
            arg = ["", w.mark(f"{LOOSE} {u.name}", u)]
        if what == "restore":
            arg = rnd.randrange(6)
        elif what == "open":
            if u.dirty:                     # (Blender asks to save first: the user does)
                continue
            arg = [rnd.choice(list(w.projects.values())), rnd.random() < 0.5]
        elif what == "update":
            if not was["parts"]:
                continue
            arg = rnd.choice("ab")
        elif what in ("save", "backup", "autosave") and not name:
            continue
        elif what == "save" and not was["project"]:           # the app's Save asks where: a new file of its own
            what, arg = "save as", os.path.join(u.home, "Documents", was["mark"] + ".blend")
        if what == "stale":                 # a quarter of an hour goes by: a crashed window's "in use" file is old
            for p in w.projects.values():
                holder = _holder(p)
                if holder and not any(x.now["pid"] == holder["pid"] and x.name == holder["user"] for x in w.users):
                    os.remove(p + ".inuse")
            w.said.append("a quarter of an hour goes by")
            continue
        if what in ("crash", "save dies", "quit"):
            if what == "save dies" and was["file"]:
                with open(was["file"] + "@", "wb") as fh:     # Blender writes "<file>@" first: only half of it is there
                    fh.write(b"BLENDER half a file")
            what = "crash" if what == "quit" and u.dirty else what
            if what == "quit":
                u("quit")
            else:
                u.crash(killed=rnd.random() < 0.1)
            u.start()
            w.said.append(f"{u.name}: {what} (had {was['mark']!r}, open {os.path.basename(was['file'])!r})")
            u.dirty = False
            w.check(before, u, was, what)
            had, best, quit_, name = was, u.best, what == "quit", name
            u.best = ""
            before, was = w.files(), dict(u.now, dirty=False)
            what = rnd.choice(["recover", "recover", "question", "question", "open"])
            arg = [rnd.choice(list(w.projects.values())), True]
        got = u(what, arg)
        w.said.append(f"{u.name}: {what} {arg if arg is not None else ''} -> {got['mark']!r} in "
                      f"{os.path.relpath(got['file'], w.place) if got['file'] else 'no file'!r}"
                      f"{' (read-only)' if got['read_only'] else ''}{' REFUSED ' + got['refused'][:160] if 'refused' in got else ''}")
        if was["mark"] == "Scene" and what in ("recover", "question") and best and w.name_of(best) == name:
            project = had["project"]
            free = not project or not (_holder(project) or {}).get("user", u.name) != u.name
            newer = best != before.get(project) and not (quit_ and what == "question")
            want = had["mark"] if quit_ and what == "recover" else best if newer else ""
            if free and want and not had["read_only"] and got["mark"] != want:
                w.fail(f"{u.name}: {what} opened {got['mark']!r}, not {want!r}")
        done = "refused" not in got and not got.get("none")
        if done and what in ("restore", "update") and was["dirty"] and was["mark"] in w.files().values():
            wrote(w, u, was["mark"])        # the open work was kept as a backup first
        if what in ("edit", "new"):
            u.dirty, u.best = True, u.best if what == "edit" else ""
        elif done and (what in ("save", "save as") or what in ("backup", "autosave") and got["made"]):
            wrote(w, u, got["mark"])
            u.dirty = u.dirty and what in ("backup", "autosave")
        elif done and what in ("restore", "recover", "question", "open"):
            u.dirty, u.best = False, ""
            u.mine.add(got["mark"])
        elif done and what == "update":
            u.dirty = True
        w.check(before, u, was, what)


def _holder(path):
    try:
        with open(path + ".inuse", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


@pytest.fixture(scope="module")
def cache(tmp_path_factory):
    """The two revisions of the model, read once."""
    from fresing_render.importer import runner
    root = str(tmp_path_factory.mktemp("cache"))
    for f in "ab":
        job = runner.ImportJob(os.path.join(HERE, "data", f"test_decals_{f}.step"), "draft", root)
        job.start()
        while not job.poll():
            time.sleep(0.05)
        assert not job.error, job.error
    return root


@pytest.fixture(scope="module")
def users(cache):
    both = [User("anna", cache), User("ben", cache)]
    yield both
    for u in both:
        u.close()


@pytest.mark.parametrize("seed", [s for s in range(FIRST, FIRST + ORDERS) if s % PARTS == PART])
def test_the_newest_work_is_on_disk_after_every_step(tmp_path, users, seed):
    play(World(tmp_path, seed, users))
    _SEEN.clear()
