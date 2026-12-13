"""Area E: the Client view's allowed operators at a release (literal ALLOWED + view_nav.OPS) vs main (fr_client_view
in the source). Usage: python3 cv_sets.py <old tag> ; prints added / dropped. Reads git only."""
import ast, re, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]

def show(tag, path):
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{tag}:{path}"], capture_output=True, text=True).stdout

def literal_set(src, name):
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            try:
                return set(ast.literal_eval(node.value))
            except Exception:
                return None
    return None

def old(tag):
    s = literal_set(show(tag, "fresing_render/blender/lock.py"), "ALLOWED") or set()
    vn = literal_set(show(tag, "fresing_render/blender/view_nav.py"), "OPS") or set()
    return s | set(vn)

def main_set():
    out = {}
    for p in list((ROOT / "fresing_render").rglob("*.py")) + [ROOT / "app_template/fresing_render/__init__.py"]:
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for cls in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
            idn = cv = None
            for st in cls.body:
                if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
                    k = st.targets[0].id
                    if k == "bl_idname" and isinstance(st.value, ast.Constant):
                        idn = st.value.value
                    if k == "fr_client_view" and isinstance(st.value, ast.Constant):
                        cv = st.value.value
            if idn and cv:
                out[idn] = (str(p.relative_to(ROOT)), cv)
    return out

if __name__ == "__main__":
    tag = sys.argv[1]
    o = old(tag)
    m = main_set()
    print(f"{tag}: {len(o)} allowed; main source: {len(m)} with fr_client_view")
    for k in sorted(set(m) - o):
        print("  ADDED  ", k, "|", m[k][0], "|", m[k][1])
    for k in sorted(o - set(m)):
        print("  DROPPED", k)
