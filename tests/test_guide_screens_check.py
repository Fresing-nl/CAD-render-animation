"""Task 0373: the guide-picture tool refuses a blank picture or one of Blender's own tab (no Fresing panel drawn)."""
import ast
import os

import numpy as np

SRC = os.path.join(os.path.dirname(__file__), "..", "tools", "guide_screens.py")


def _check():
    tree = ast.parse(open(SRC, encoding="utf-8").read())
    return _funcs(tree)["picture_problem"]


def _funcs(tree=None):
    tree = tree or ast.parse(open(SRC, encoding="utf-8").read())
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef)
           and n.name in ("picture_problem", "side_background", "trim_sidebar", "crop_region")]
    ns: dict = {}
    exec(compile(ast.Module(fns, []), SRC, "exec"), ns)
    return ns


def _panel(h=300, w=300):
    im = np.full((h, w, 3), 60, np.uint8)
    for y in range(10, h - 20, 40):                 # rows of labels and buttons
        im[y:y + 14, 20:w - 20] = 120
    return im


def test_a_drawn_panel_passes():
    assert _check()(_panel(), 3) == ""


def test_nothing_drawn_is_refused():
    assert "Item tab" in _check()(_panel(), 0)


def test_a_blank_picture_is_refused():
    assert _check()(np.full((300, 300, 3), 60, np.uint8), 1)


def test_a_tiny_picture_is_refused():
    assert "px" in _check()(_panel(20, 100), 1)


def test_start_code_sets_the_workspace_itself():
    src = open(SRC, encoding="utf-8").read()
    assert "def all_functions" in src and src.count("all_functions()") >= 3


def _with_green_bar(im, x=6, colour=(110, 180, 90)):
    im = im.copy()
    im[:, 12:12 + x] = colour                              # task 0481a: the left bar stands where the old sample was taken
    return im


def test_a_panel_with_the_green_left_bar_passes():
    """Task 0720: it was judged "nearly empty (92 % drawn, 1 band)" – the sample at (h-3, 2) was the bar."""
    assert _check()(_with_green_bar(_panel()), 3) == ""


def test_the_background_is_not_the_bar():
    assert tuple(_funcs()["side_background"](_with_green_bar(_panel()))) == (60, 60, 60)


def test_the_left_panel_is_trimmed_without_a_tab_strip_and_to_its_content():
    """Task 0720: the Workspace row (left panel) came out 435 x 6369; trimmed it is as high as what is drawn."""
    im = np.full((2000, 300, 3), 60, np.uint8)
    im[10:120, 40:280] = 130
    im[10:120, 12:18] = (110, 180, 90)               # the bar stands beside the drawn panel only
    out = _funcs()["trim_sidebar"](im, strip_tabs=False)
    assert out.shape[0] < 140 and out.shape[1] < 300


def test_the_workspace_picture_is_taken_from_the_left_panel_and_waits_for_a_still_screen():
    src = open(SRC, encoding="utf-8").read()
    assert '"panel_top_workspace"' in src and 'r.type == "TOOLS"' in src
    assert "def stable(" in src and 'if not stable(name)' in src
