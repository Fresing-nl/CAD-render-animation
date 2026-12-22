"""0829c: 0809's rule (tests/test_list_items_rule.py) follows ONE level of called functions. The same rule through every
level: a function "changes a list" also when something it calls (however deep) does. Prints what the rule does not see."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import ast
import test_list_items_rule as R

mods = R.package_modules()
shallow = R.problems(mods)
init = R.Package.__init__
CALLS = {}

def deep(self, mods, lists):
    init(self, mods, lists)
    calls = {k: {self.resolve(k[0], n) for n in ast.walk(fn) if isinstance(n, ast.Call)} - {None} for k, fn in self.funcs.items()}
    why = {k: {l: () for l in v} for k, v in self.grows.items()}
    changed = True
    while changed:
        changed = False
        for k, cs in calls.items():
            for c in cs:
                for l in list(self.grows.get(c, ())):
                    if l not in self.grows[k]:
                        self.grows[k].add(l); why[k][l] = c; changed = True
    self.why = why
    CALLS["pkg"] = self
R.Package.__init__ = deep
d = R.problems(mods)
for k in sorted(set(d) - set(shallow)):
    print(d[k])
print(len(shallow), "by the rule,", len(d), "through every level")
print("\nhow each change is reached:")
pkg = CALLS["pkg"]
def chain(k, l):
    out = [k]
    while pkg.why[k].get(l):
        k = pkg.why[k][l]; out.append(k)
    return " > ".join(f"{m.split('/')[-1]}:{f}" for m, f in out)
for mod, fn, l in (("blender/joints.py", "set_follows", "fresing.joints"), ("blender/joints.py", "set_axis", "fresing.joints"),
                   ("blender/joints.py", "world_of", "fresing.joints"), ("blender/joints.py", "cad_pose", "fresing.joints"),
                   ("blender/joints.py", "add_members", "fresing.joints"), ("blender/joints.py", "set_base", "fresing.joints"),
                   ("blender/joints.py", "_take_out", "fresing.joints"), ("blender/grips.py", "switch_side", "contacts"),
                   ("blender/animation.py", "clear_keys", "fresing.joints")):
    if (mod, fn) in pkg.funcs:
        print(" ", chain((mod, fn), l) if l in pkg.grows[(mod, fn)] else f"{fn}: {pkg.grows[(mod, fn)]}")
