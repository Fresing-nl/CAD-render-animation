"""Task 0442: nodes whose sockets moved between Blender 5.2 and 5.3 are never picked by number (study 0417)."""
import re
from pathlib import Path

# Source: study 0417 section 2. node type -> first input number that is no longer the same in 5.3
# (Vector Transform got a new first input, LightIndex; Principled BSDF from no. 20, Glass from no. 2).
MOVED_NODES = {"ShaderNodeVectorTransform": 0, "ShaderNodeBsdfPrincipled": 20, "ShaderNodeBsdfGlass": 2}

ROOT = Path(__file__).resolve().parent.parent / "fresing_render"
ASSIGN = re.compile(r"^\s*(\w+)\s*=\s*(.*)")
CREATE = re.compile(r"node\(\s*[\"'](\w+)[\"']")
INPUT = r"\b%s\.inputs\[\s*(\d+)\s*\]"


def problems_in(text, name="<text>"):
    """Lines that pick an input of a moved node by number. A variable counts as that node from the line that makes
    it until it is assigned again."""
    # Task 0583c: only the variables that hold a moved node are kept (a variable assigned anything else is dropped –
    # it could never give a line), and each line is first looked at for ".inputs[" at all. The same lines are found;
    # looking at every variable ever assigned on every line took 4–7 min on GitHub.
    out, kind = [], {}
    for i, line in enumerate(text.splitlines(), 1):
        if kind and ".inputs[" in line.replace(" ", ""):
            for var, t in kind.items():
                for m in re.finditer(INPUT % re.escape(var), line):
                    if int(m.group(1)) >= MOVED_NODES[t]:
                        out.append(f"{name}:{i}: {line.strip()}")
        m = ASSIGN.match(line)
        if m:
            c = CREATE.search(m.group(2))
            if c and c.group(1) in MOVED_NODES:
                kind[m.group(1)] = c.group(1)
            else:
                kind.pop(m.group(1), None)
    return out


def test_no_moved_node_is_picked_by_socket_number():
    found = []
    for path in sorted(ROOT.rglob("*.py")):
        found += problems_in(path.read_text(encoding="utf-8"), str(path.relative_to(ROOT.parent)))
    assert found == []


def test_the_scan_sees_a_bad_line_and_leaves_good_ones():
    bad = 'vt = b.node("ShaderNodeVectorTransform")\nvt.inputs[0].default_value = 1\n'
    assert len(problems_in(bad)) == 1
    assert problems_in('vt = b.node("ShaderNodeVectorTransform")\nvt.inputs["Vector"].default_value = 1\n') == []
    assert problems_in(bad + 'vt = b.node("ShaderNodeMix")\nvt.inputs[0].default_value = 1\n') == problems_in(bad)
    assert problems_in('p = b.node("ShaderNodeBsdfPrincipled")\np.inputs[3].default_value = 1\n') == []
    assert len(problems_in('p = b.node("ShaderNodeBsdfPrincipled")\np.inputs[21].default_value = 1\n')) == 1
