"""Time only our callbacks with Python 3.13 local monitoring events (1054a).

No wrapping Blender's callbacks, changing their identities, installing a profiler,
or tracing ordinary Python calls. Watch the places that *register* timers and
draw handlers, including ones installed later, e.g. while picking a point.
"""
import dis
import sys
from threading import get_ident
from time import perf_counter
from types import CodeType, FunctionType

import bpy

M = sys.monitoring
E = M.events


class Hooks:
    def __init__(self, recorder, area_id):
        self.recorder = recorder
        self.area_id = area_id
        self.thread = get_ident()
        self.labels = {}
        self.watched = {}
        self.active = None
        self.stack = []
        self.receivers = {}
        self.tool = None
        self.events = {E.PY_START: self.enter, E.PY_RETURN: self.leave,
                       E.PY_UNWIND: self.unwind, E.CALL: self.call}

    def enable(self, code, events):
        key = id(code)
        self.watched[key] = code
        M.set_local_events(self.tool, code, M.get_local_events(self.tool, code) | events)

    def time(self, callback, label):
        code = getattr(callback, "__code__", None)
        if code and id(code) not in self.labels:
            self.labels[id(code)] = label
            self.enable(code, E.PY_START | E.PY_RETURN)

    def enter(self, code, offset):
        if get_ident() == self.thread:
            # Most draws have no timed child. Allocate only when nesting.
            if self.active is not None:
                self.stack.append((self.active, self.begin, self.children))
            self.active = code
            self.children = 0.
            self.begin = perf_counter()

    def leave(self, code, offset, result):
        if self.active is code and get_ident() == self.thread:
            now = perf_counter()
            begin = self.begin
            self.recorder.work(self.labels[id(code)], begin, now, self.children)
            if self.stack:
                self.active, self.begin, self.children = self.stack.pop()
                self.children += now - begin
            else:
                self.active = None

    def unwind(self, code, offset, exc):
        if self.active is code:
            self.leave(code, offset, None)

    def call(self, code, offset, fn, first):
        try:
            if fn is bpy.app.timers.register or getattr(fn, "__name__", "") == "draw_handler_add":
                if isinstance(first, FunctionType) and first.__module__.startswith(__package__ + "."):
                    kind = "timer" if fn is bpy.app.timers.register else "drawing"
                    self.time(first, f"{kind} {first.__module__.split('.')[-1]}.{first.__name__}")
            elif type(fn).__name__ == "bpy_func" and "tag_redraw()" in repr(fn):
                # RNA bound calls expose no __self__. Resolve a simple local
                # receiver (area/region in a loop), else mark the context.
                name = self.receivers.get((id(code), offset))
                receiver = sys._getframe(1).f_locals.get(name) if name else None
                area = self.area_id(receiver)
                self.recorder.redraws.append((perf_counter(), area, self.callers.get(id(code), "redraw")))
            else:
                return M.DISABLE
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError):
            pass  # a disappearing window must never stop its caller

    def scan(self, code, module):
        names = code.co_names
        if "tag_redraw" in names:
            self.callers[id(code)] = module + "." + code.co_name
            # A zero-argument method call on a local variable.
            ins = list(dis.get_instructions(code))
            for i, op in enumerate(ins):
                if op.opname == "CALL" and op.arg == 0 and ins[i-1].argval == "tag_redraw":
                    if ins[i-2].opname.startswith("LOAD_FAST"):
                        self.receivers[id(code), op.offset] = ins[i-2].argval
        if "draw_handler_add" in names or ("timers" in names and "register" in names):
            # Also catch registrations made before our installation.
            ins = list(dis.get_instructions(code))
            for prev, op in zip(ins, ins[1:]):
                if prev.argval in ("register", "draw_handler_add") and op.opname == "LOAD_GLOBAL":
                    f = vars(sys.modules[__package__ + "." + module]).get(op.argval)
                    if isinstance(f, FunctionType) and f.__module__ == __package__ + "." + module:
                        kind = "timer" if prev.argval == "register" else "drawing"
                        self.time(f, f"{kind} {module}.{f.__name__}")
        if "tag_redraw" in names or "draw_handler_add" in names or "timers" in names and "register" in names:
            self.enable(code, E.CALL)
        for obj in code.co_consts:
            if isinstance(obj, CodeType):
                self.scan(obj, module)

    def handlers(self):
        for group in bpy.app.handlers:
            if isinstance(group, list):
                for f in group:
                    if isinstance(f, FunctionType) and f.__module__.startswith(__package__ + "."):
                        self.time(f, f"handler {f.__module__.split('.')[-1]}.{f.__name__}")

    def install(self):
        tool = next((i for i in (3, 4) if M.get_tool(i) is None), None)
        if tool is None:
            return
        M.use_tool_id(tool, "Fresing speed recorder")
        self.tool = tool
        self.callers = {}
        for event, callback in self.events.items():
            M.register_callback(self.tool, event, callback)
        M.set_events(self.tool, E.PY_UNWIND)
        for key, module in tuple(sys.modules.items()):
            if not key.startswith(__package__ + ".") or module is None or key.startswith(__package__ + ".speed_"):
                continue
            short = key[len(__package__)+1:]
            for obj in tuple(vars(module).values()):
                if isinstance(obj, FunctionType) and obj.__module__ == key:
                    self.scan(obj.__code__, short)
                elif isinstance(obj, type) and obj.__module__ == key:
                    for name, f in vars(obj).items():
                        if not isinstance(f, FunctionType):
                            continue
                        f = getattr(f, "_fr_body", f)
                        # Usage and review guards share one wrapper code object.
                        while "fn" in f.__code__.co_freevars:
                            inner = f.__closure__[f.__code__.co_freevars.index("fn")].cell_contents
                            if not isinstance(inner, FunctionType) or inner is f:
                                break
                            f = inner
                        self.scan(f.__code__, short)
                        if name in ("invoke", "execute", "modal") and issubclass(obj, bpy.types.Operator):
                            self.time(f, "button " + (getattr(obj, "bl_label", "") or obj.__name__))
                        if name in ("draw", "draw_header", "draw_header_preset", "draw_item"):
                            title = getattr(obj, "bl_label", "") or obj.__name__
                            self.time(f, "panel " + " ".join(title.split()))
        self.handlers()

    def remove(self):
        if self.tool is None:
            return
        M.set_events(self.tool, 0)
        for code in self.watched.values():
            M.set_local_events(self.tool, code, 0)
        for event in self.events:
            M.register_callback(self.tool, event, None)
        M.free_tool_id(self.tool)
        self.tool = None
        self.active = None
        self.stack.clear()
