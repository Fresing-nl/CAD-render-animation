"""Task 0809: an item of a Blender list is never used after the list changed (the rule as a test).

``b = a.blocks[i]`` points INTO the list's memory. ``add()`` (and ``remove`` / ``move`` / ``clear``) may move the whole
list, so ``b`` then points at freed memory: Duplicate step stopped the app that way (crash hunt 0724 F1). After a
change every item is taken again by its index or name.

This reads the code (no Blender). In every function of the package it follows the statements (branches, loops,
``continue`` / ``return``) and notes which names hold an item of one of the app's lists (every ``CollectionProperty``):
from ``[i]``, ``.get()``, ``.add()``, ``next(… for x in list)``, a ``for`` over it, or a function that returns one. A
change of that list – written there or in a function it calls, however many calls down (task 0835k) – makes those
names stale; reading one afterwards fails.

    ~/venv/bin/python tests/test_list_items_rule.py     # every place, with the line that changed the list
"""
from __future__ import annotations

import ast
import functools
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "fresing_render")
CHANGES = {"add", "remove", "move", "clear"}

# "file.py:function:name" -> why it is right. A line that finds nothing any more fails too.
_PLAIN = "another list of the same name: a plain Python list, not the Blender one that changes"
EXCEPTIONS: dict[str, str] = {
    "blender/camera_path.py:copy_path:p": "src's points are read while dst's list grows: two different lists",
    "blender/lifting_multi.py:check:e": _PLAIN,        # ck.events
    "blender/ops_main.py:apply_template:sch": _PLAIN,  # the template's schemes
    "blender/own_gear.py:fill_fields:p": _PLAIN,       # the gear file's positions
    "blender/setup_crane.py:fill_charts:ch": _PLAIN,   # the library entry's charts
}


def package_modules(root: str = PKG) -> dict:
    out = {}
    for dirpath, _dirs, files in os.walk(root):
        for f in files:
            if f.endswith(".py"):
                path = os.path.join(dirpath, f)
                with open(path, encoding="utf-8") as h:
                    out[os.path.relpath(path, root).replace(os.sep, "/")] = ast.parse(h.read())
    return out


def list_names(mods: dict) -> dict:
    """name -> how many classes declare a list of that name."""
    out: dict = {}
    for t in mods.values():
        for n in ast.walk(t):
            if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and isinstance(n.annotation, ast.Call) \
                    and getattr(n.annotation.func, "id", getattr(n.annotation.func, "attr", "")) == "CollectionProperty":
                out[n.target.id] = out.get(n.target.id, 0) + 1
            # task 0880b: a list a module declares for the project – SCENE_PROPS = {"name": CollectionProperty(…)}
            if isinstance(n, (ast.Assign, ast.AnnAssign)) and isinstance(n.value, ast.Dict) \
                    and any(getattr(x, "id", "").endswith("_PROPS")
                            for x in (n.targets if isinstance(n, ast.Assign) else [n.target])):
                for key, v in zip(n.value.keys, n.value.values):
                    if isinstance(key, ast.Constant) and isinstance(v, ast.Call) \
                            and getattr(v.func, "id", getattr(v.func, "attr", "")) == "CollectionProperty":
                        out[key.value] = out.get(key.value, 0) + 1
    return out


def fresing_names(tree) -> set:
    """Names this code binds to the project's settings (``s = scene.fresing``)."""
    return {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Attribute)
            and n.value.attr == "fresing" for t in n.targets if isinstance(t, ast.Name)}


class Package:
    def __init__(self, mods: dict, lists: dict):
        self.mods, self.lists = mods, lists
        self.root = {m: fresing_names(t) for m, t in mods.items()}
        self.funcs = {(m, fn.name): fn for m, t in mods.items() for fn in ast.walk(t)
                      if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.aliases = {m: self._aliases(m, t) for m, t in mods.items()}
        self.grows = {k: set() for k in self.funcs}      # function -> lists its own lines change
        self.gives = {k: set() for k in self.funcs}      # function -> lists whose item it returns
        for key, fn in self.funcs.items():
            for n in ast.walk(fn):
                if isinstance(n, ast.Call):
                    changed = self.changed_by(key[0], n)
                    if changed:
                        self.grows[key].add(changed)
                if isinstance(n, ast.Return) and n.value is not None and self.item_of(key[0], n.value):
                    self.gives[key].add(self.item_of(key[0], n.value))
        self._follow_calls()

    def _follow_calls(self):
        """A function changes a list also when something it calls does, at any depth (task 0835k)."""
        calls = {key: {self.resolve(key[0], n) for n in ast.walk(fn) if isinstance(n, ast.Call)} - {None}
                 for key, fn in self.funcs.items()}
        more = True
        while more:
            more = False
            for key, called in calls.items():
                for to in called:
                    new = self.grows[to] - self.grows[key]
                    if new:
                        self.grows[key] |= new
                        more = True

    def _aliases(self, module: str, tree) -> dict:
        """name -> a module of the package, or (module, function)."""
        out = {}
        here = module.split("/")[:-1]
        for n in ast.walk(tree):
            if not isinstance(n, ast.ImportFrom) or not n.level:
                continue
            base = here[:len(here) - (n.level - 1)] + (n.module.split(".") if n.module else [])
            for a in n.names:
                name = a.asname or a.name
                sub = "/".join(base + [a.name])
                if sub + ".py" in self.mods:
                    out[name] = sub + ".py"
                elif sub + "/__init__.py" in self.mods:
                    out[name] = sub + "/__init__.py"
                else:
                    src = "/".join(base) + ".py"
                    out[name] = (src if src in self.mods else "/".join(base + ["__init__.py"]), a.name)
        return out

    def resolve(self, module: str, call):
        f = call.func
        if isinstance(f, ast.Name):
            if (module, f.id) in self.funcs:
                return module, f.id
            a = self.aliases[module].get(f.id)
            return a if isinstance(a, tuple) and a in self.funcs else None
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
            a = self.aliases[module].get(f.value.id)
            if isinstance(a, str) and (a, f.attr) in self.funcs:
                return a, f.attr
        return None

    def which(self, module: str, n):
        """The list ``x.blocks`` names. A name several classes declare is told apart by what holds it."""
        if not isinstance(n, ast.Attribute) or n.attr not in self.lists:
            return None
        if self.lists[n.attr] < 2:
            return n.attr
        base = n.value
        holder = base.id if isinstance(base, ast.Name) else base.attr if isinstance(base, ast.Attribute) else "?"
        if holder in self.root[module]:
            holder = "fresing"
        return f"{holder}.{n.attr}"

    def changed_by(self, module: str, call):
        f = call.func
        if isinstance(f, ast.Attribute) and f.attr in CHANGES:
            return self.which(module, f.value)
        return None

    def over(self, module: str, n):
        """The list an iteration walks: ``x.blocks``, also inside enumerate / reversed / list."""
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("enumerate", "reversed", "list") and n.args:
            return self.over(module, n.args[0])
        return self.which(module, n)

    def item_of(self, module: str, n):
        if isinstance(n, ast.Subscript) and not isinstance(n.slice, ast.Slice):
            return self.which(module, n.value)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("get", "add"):
            return self.which(module, n.func.value)
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "next" and n.args \
                and isinstance(n.args[0], ast.GeneratorExp):
            g = n.args[0]
            first = g.generators[0]
            if isinstance(g.elt, ast.Name) and isinstance(first.target, ast.Name) and g.elt.id == first.target.id:
                return self.over(module, first.iter)
        if isinstance(n, ast.IfExp):
            return self.item_of(module, n.body) or self.item_of(module, n.orelse)
        if isinstance(n, ast.BoolOp):
            return next(filter(None, (self.item_of(module, v) for v in n.values)), None)
        return None


def merge(*states):
    """Where paths meet: a name is stale when it is stale on any of them. None = no path gets here."""
    live = [s for s in states if s is not None]
    if not live:
        return None
    out = {}
    for s in live:
        for k, v in s.items():
            if k not in out or (out[k][1] is None and v[1] is not None):
                out[k] = v
    return out


class Follow:
    """One function, statement by statement. State: name -> (list, (line, call) that made it stale or None)."""

    def __init__(self, pkg: Package, module: str):
        self.pkg, self.module = pkg, module
        self.found = {}                    # name -> (use line, list, change line, change)
        self.loops = []                    # (continue states, break states)

    def expr(self, n, st):
        if n is None or isinstance(n, ast.Lambda):
            return
        if isinstance(n, ast.Name):
            if isinstance(n.ctx, ast.Load) and n.id in st and st[n.id][1] is not None:
                lst, (line, what) = st[n.id]
                self.found.setdefault(n.id, (n.lineno, lst, line, what))
            return
        if isinstance(n, ast.Compare) and all(isinstance(o, (ast.Is, ast.IsNot)) for o in n.ops) \
                and isinstance(n.left, ast.Name) and all(isinstance(c, ast.Constant) for c in n.comparators):
            return                         # "x is None" reads nothing of the item
        if isinstance(n, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            own = {t.id for g in n.generators for t in ast.walk(g.target) if isinstance(t, ast.Name)}
            inner = {k: v for k, v in st.items() if k not in own}     # its own names are not the outer ones
            for g in n.generators:
                for part in (g.iter, *g.ifs):
                    self.expr(part, inner)
            for part in ([n.key, n.value] if isinstance(n, ast.DictComp) else [n.elt]):
                self.expr(part, inner)
            st.update({k: v for k, v in inner.items() if k in st})
            return
        for c in ast.iter_child_nodes(n):
            self.expr(c, st)
        if isinstance(n, ast.Call):
            changed = set()
            direct = self.pkg.changed_by(self.module, n)
            if direct:
                changed.add(direct)
            target = self.pkg.resolve(self.module, n)
            if target:
                changed |= self.pkg.grows[target]
            for lst in changed:                     # "#list": this path changed it (a loop over it asks)
                st["#" + lst] = (lst, (n.lineno, ast.unparse(n.func)))
            for name, (lst, was) in list(st.items()):
                if lst in changed and was is None:
                    st[name] = (lst, (n.lineno, ast.unparse(n.func)))

    def bind(self, target, value, st):
        if isinstance(target, ast.Name):
            lst = self.pkg.item_of(self.module, value) if value is not None else None
            if lst is None and isinstance(value, ast.Call):
                to = self.pkg.resolve(self.module, value)
                lst = next(iter(sorted(self.pkg.gives[to])), None) if to else None
            if lst is None and isinstance(value, ast.Name) and value.id in st:
                st[target.id] = st[value.id]
                return
            st.pop(target.id, None)
            if lst:
                st[target.id] = (lst, None)
        elif isinstance(target, (ast.Tuple, ast.List)):
            values = value.elts if isinstance(value, ast.Tuple) and len(value.elts) == len(target.elts) \
                else [None] * len(target.elts)
            for t, v in zip(target.elts, values):
                self.bind(t, v, st)
        else:
            self.expr(target, st)

    def block(self, stmts, st):
        for s in stmts:
            if st is None:
                return None
            st = self.stmt(s, st)
        return st

    def stmt(self, s, st):
        st = dict(st)
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return st
        if isinstance(s, (ast.Return, ast.Raise)):
            for c in ast.iter_child_nodes(s):
                self.expr(c, st)
            return None
        if isinstance(s, (ast.Continue, ast.Break)):
            if self.loops:
                self.loops[-1][isinstance(s, ast.Break)].append(st)
            return None
        if isinstance(s, (ast.Assign, ast.AnnAssign)):
            self.expr(s.value, st)
            for t in (s.targets if isinstance(s, ast.Assign) else [s.target]):
                self.bind(t, s.value, st)
            return st
        if isinstance(s, ast.AugAssign):
            self.expr(s.value, st)
            self.expr(s.target.value if isinstance(s.target, (ast.Attribute, ast.Subscript))
                      else ast.Name(s.target.id, ast.Load(), lineno=s.lineno), st)
            return st
        if isinstance(s, ast.If):
            self.expr(s.test, st)
            return merge(self.block(s.body, st), self.block(s.orelse, st))
        if isinstance(s, (ast.For, ast.While)):
            return self.loop(s, st)
        if isinstance(s, ast.Try):
            done = self.block(s.body, st)
            caught = [self.block(h.body, merge(st, done)) for h in s.handlers]
            out = merge(self.block(s.orelse, done) if done is not None else None, *caught)
            if s.finalbody:
                after = self.block(s.finalbody, out if out is not None else merge(st, done))
                return after if out is not None else None
            return out
        if isinstance(s, ast.With):
            for item in s.items:
                self.expr(item.context_expr, st)
                if item.optional_vars is not None:
                    self.bind(item.optional_vars, None, st)
            return self.block(s.body, st)
        for c in ast.iter_child_nodes(s):
            self.expr(c, st)
        return st

    def loop(self, s, st):
        is_for = isinstance(s, ast.For)
        lst = None
        if is_for:
            self.expr(s.iter, st)
            # list(…) / reversed(…) over items of a list that the body changes is as stale as the list itself
            lst = self.pkg.over(self.module, s.iter)
        walked, breaks, state = None, [], dict(st)
        for _pass in range(2):               # twice: what one round changes, the next one reads
            inside = {k: v for k, v in state.items() if k != "#" + str(lst)}
            if is_for:
                self.bind(s.target, None, inside)
                if lst:
                    name = s.target
                    if isinstance(name, ast.Tuple) and name.elts:
                        name = name.elts[-1]
                    if isinstance(name, ast.Name):
                        inside[name.id] = (lst, walked)
            else:
                self.expr(s.test, inside)
            self.loops.append(([], []))
            end = self.block(s.body, inside)
            continues, broke = self.loops.pop()
            breaks += broke
            back = merge(end, *continues)
            if back is not None:
                if lst and is_for:                  # the body changed the list it walks and goes round again
                    walked = back.get("#" + lst, (lst, walked))[1]
                state, old = merge(state, back), state
                if state == old:            # nothing new to read in a second round
                    break
        out = self.block(s.orelse, state) if s.orelse else state
        return merge(out, *breaks)


def problems(mods: dict) -> dict:
    """"file.py:function:name" -> the sentence that says what is wrong there."""
    mods = {m: t for m, t in mods.items() if not m.startswith("core/")}   # core has no Blender lists
    pkg = Package({**mods}, list_names(mods))
    out = {}
    for module, tree in sorted(mods.items()):
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            f = Follow(pkg, module)
            f.block(fn.body, {})
            for name, (line, lst, at, what) in f.found.items():
                out[f"{module}:{fn.name}:{name}"] = (
                    f"{module}:{line} {fn.name}: '{name}' is an item of '{lst}', read after {what}() at line {at} "
                    "changed that list – take it again by its index or name")
    return out


@functools.lru_cache(maxsize=1)
def found_in_package() -> dict:
    return problems(package_modules())


def test_no_list_item_is_used_after_its_list_changed():
    found = found_in_package()
    bad = [text for key, text in found.items() if key not in EXCEPTIONS]
    assert not bad, "\n".join(bad)


def test_every_exception_is_still_needed():
    found = found_in_package()
    assert not [k for k in EXCEPTIONS if k not in found]


PLANTED = '''
class P:
    blocks: CollectionProperty(type=B)

def duplicate(a, i):
    b = a.blocks[i]
    nb = a.blocks.add()
    nb.start = b.start

def grow(a):
    a.blocks.add()

def through_a_helper(a):
    fly = next(x for x in a.blocks if x.kind)
    grow(a)
    fly.enabled = False

def deeper(a):
    through_a_helper_grow(a)

def through_a_helper_grow(a):
    grow(a)

def two_levels_down(a, i):
    d = a.blocks[i]
    deeper(a)
    d.enabled = False

def next_round(a, n):
    first = a.blocks[0]
    for _i in range(n):
        a.blocks.add().start = first.start

def over_the_list(a):
    for x in a.blocks:
        a.blocks.add().start = x.start

def leaves_at_once(a):
    for i, x in enumerate(a.blocks):
        if x.name:
            a.blocks.remove(i)
            break

def removed(a, i):
    c = a.blocks[i]
    a.blocks.remove(i)
    return c.name

def right(a, i):
    a.blocks.add()
    b = a.blocks[i]
    for k in reversed(range(len(a.blocks))):
        c = a.blocks[k]
        if not c.name:
            a.blocks.remove(k)
            continue
        c.start = 0.0
    b = a.blocks[i]
    return b.start
'''


def test_it_finds_a_planted_mistake():
    found = problems({"planted.py": ast.parse(PLANTED)})
    assert sorted(found) == ["planted.py:duplicate:b", "planted.py:next_round:first",
                             "planted.py:over_the_list:x", "planted.py:removed:c",
                             "planted.py:through_a_helper:fly", "planted.py:two_levels_down:d"], "\n".join(found.values())


if __name__ == "__main__":
    for line in problems(package_modules()).values():
        print(line)
