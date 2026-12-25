"""The plants' plain colours, read out of the app's table (blender/maker_scatter.py MATS) without starting Blender."""
import ast, os
_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "fresing_render", "blender", "maker_scatter.py")
_t = next(n.value for n in ast.walk(ast.parse(open(_f, encoding="utf-8").read())) if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "MATS")
COLOUR = {}
for k, v in zip(_t.keys, _t.values):
    try:
        w = ast.literal_eval(v)
        COLOUR[ast.literal_eval(k)] = tuple((a + b) / 2 for a, b in zip(w[1], w[2] if len(w) > 2 else w[1]))
    except (ValueError, TypeError, IndexError):
        pass
