"""Every way Windows has to read a steering wheel, through ctypes, nothing installed (task 0846f, the owner's test).

No Blender. Each way: ``open()`` (raises ``No`` with plain words), ``read()`` -> {part: number} over all its devices, ``about``
= lines on what it found, ``scan()`` = look for devices again. Numbers are as Windows gives them, nothing is scaled.

The tables of functions (the index of each COM call) and the GUIDs were taken from the headers: dinput.h and
windows.gaming.input.idl (Wine), GameInput.h v0 (microsoftconnect/GameInput).
"""
from __future__ import annotations

import ctypes as C
import subprocess
import sys
from ctypes import POINTER, byref, c_double, c_float, c_int32, c_uint8, c_uint16, c_uint32, c_uint64, c_void_p, sizeof

WIN = sys.platform == "win32"
SYSTEM32 = 0x800
HRESULT = c_int32
NO_WINDOW = 0x08000000


class No(Exception):
    """This way does not work here; the text says why."""


class GUID(C.Structure):
    _fields_ = [("a", c_uint32), ("b", c_uint16), ("c", c_uint16), ("d", c_uint8 * 8)]

    @classmethod
    def of(cls, text: str) -> "GUID":
        h = text.replace("-", "")
        return cls(int(h[:8], 16), int(h[8:12], 16), int(h[12:16], 16), (c_uint8 * 8)(*bytes.fromhex(h[16:])))


def dll(name: str):
    try:
        return C.WinDLL(name, winmode=SYSTEM32)
    except OSError:
        raise No(f"{name} is not on this PC") from None


def call(ptr, index: int, *args, types=(), res=HRESULT):
    """The COM function at ``index`` of an interface."""
    table = C.cast(ptr, POINTER(POINTER(c_void_p))).contents
    return C.WINFUNCTYPE(res, c_void_p, *types)(table[index])(ptr, *args)


def must(hr: int, what: str) -> None:
    if hr < 0:
        raise No(f"{what} failed (0x{hr & 0xFFFFFFFF:08X})")


def release(ptr) -> None:
    if ptr:
        call(ptr, 2, res=c_uint32)


def usb(vid: int, pid: int) -> str:
    return f"{vid:04X}:{pid:04X}"


class Way:
    key = title = ""

    def __init__(self):
        self.about: list[str] = []
        self.names: list[str] = []                # the devices that are there now

    def open(self) -> None: ...
    def scan(self) -> None: ...
    def read(self) -> dict: return {}
    def close(self) -> None: ...


# ---------------------------------------------------------------- XInput

class XInput(Way):
    key, title = "xinput", "XInput (Xbox controllers)"

    class STATE(C.Structure):
        _fields_ = [("packet", c_uint32), ("buttons", c_uint16), ("lt", c_uint8), ("rt", c_uint8),
                    ("lx", C.c_int16), ("ly", C.c_int16), ("rx", C.c_int16), ("ry", C.c_int16)]

    def open(self):
        self.get = dll("xinput1_4.dll").XInputGetState
        self.get.argtypes, self.get.restype = [c_uint32, POINTER(self.STATE)], c_uint32
        self.scan()

    def scan(self):
        self.slots = [i for i in range(4) if self.get(i, byref(self.STATE())) == 0]
        self.names = [f"controller {i + 1}" for i in self.slots]
        self.about = [f"  {n}" for n in self.names]

    def read(self):
        out = {}
        for i in self.slots:
            s = self.STATE()
            if self.get(i, byref(s)) == 0:
                n = f"controller {i + 1}"
                out.update({f"{n} / {k}": getattr(s, k) for k in ("lt", "rt", "lx", "ly", "rx", "ry")})
                out.update({f"{n} / button {b + 1}": s.buttons >> b & 1 for b in range(16)})
        return out


# ---------------------------------------------------------------- winmm

class WinMM(Way):
    key, title = "winmm", "The old joystick call (winmm)"

    class CAPS(C.Structure):
        _fields_ = [("mid", c_uint16), ("pid", c_uint16), ("name", C.c_wchar * 32)] + [
            (n, c_uint32) for n in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax", "buttons", "pmin", "pmax", "rmin", "rmax",
                                    "umin", "umax", "vmin", "vmax", "caps", "maxaxes", "axes", "maxbuttons")] + [
            ("key", C.c_wchar * 32), ("vxd", C.c_wchar * 260)]

    class INFO(C.Structure):
        _fields_ = [(n, c_uint32) for n in ("size", "flags", "x", "y", "z", "r", "u", "v", "buttons", "number", "pov", "r1", "r2")]

    def open(self):
        self.mm = dll("winmm.dll")
        self.scan()

    def _pos(self, i):
        s = self.INFO(size=sizeof(self.INFO), flags=0xFF)
        return s if self.mm.joyGetPosEx(c_uint32(i), byref(s)) == 0 else None

    def scan(self):
        self.mm.joyConfigChanged(0)              # without it winmm keeps the list of its first call
        self.found, self.names, self.about = [], [], []
        for i in range(min(16, self.mm.joyGetNumDevs())):
            c = self.CAPS()
            if self._pos(i) is None or self.mm.joyGetDevCapsW(C.c_size_t(i), byref(c), sizeof(c)) != 0:
                continue
            name = f"{i + 1} {usb(c.mid, c.pid)}"
            self.found.append((i, name, c.buttons))
            self.names.append(name)
            self.about.append(f"  {name} \"{c.name}\": {c.axes} axes, {c.buttons} buttons, x {c.xmin}..{c.xmax}")

    def read(self):
        out = {}
        for i, name, buttons in self.found:
            s = self._pos(i)
            if s is None:
                continue
            out.update({f"{name} / {a}": getattr(s, a) for a in "xyzruv"})
            out[f"{name} / cross"] = -1 if s.pov in (0xFFFF, 0xFFFFFFFF) else s.pov // 100
            out.update({f"{name} / button {b + 1}": s.buttons >> b & 1 for b in range(min(32, buttons))})
        return out


# ---------------------------------------------------------------- DirectInput

class DIDEVICEINSTANCE(C.Structure):
    _fields_ = [("size", c_uint32), ("instance", GUID), ("product", GUID), ("type", c_uint32), ("name", C.c_wchar * 260),
                ("product_name", C.c_wchar * 260), ("ff", GUID), ("page", c_uint16), ("usage", c_uint16)]


class DIOBJECT(C.Structure):
    _fields_ = [("size", c_uint32), ("guid", GUID), ("ofs", c_uint32), ("type", c_uint32), ("flags", c_uint32),
                ("name", C.c_wchar * 260), ("ffmax", c_uint32), ("ffres", c_uint32), ("coll", c_uint16), ("desig", c_uint16),
                ("page", c_uint16), ("usage", c_uint16), ("dim", c_uint32), ("exp", c_uint16), ("report", c_uint16)]


class DICAPS(C.Structure):
    _fields_ = [(n, c_uint32) for n in ("size", "flags", "type", "axes", "buttons", "povs", "ffperiod", "ffres", "firmware",
                                        "hardware", "ffdriver")]


class DIFIELD(C.Structure):
    _fields_ = [("guid", c_void_p), ("ofs", c_uint32), ("type", c_uint32), ("flags", c_uint32)]


class DIFORMAT(C.Structure):
    _fields_ = [("size", c_uint32), ("objsize", c_uint32), ("flags", c_uint32), ("datasize", c_uint32), ("n", c_uint32),
                ("fields", POINTER(DIFIELD))]


class DIPROP(C.Structure):                       # DIPROPRANGE; DIPROPDWORD is the same without the last number
    _fields_ = [("size", c_uint32), ("header", c_uint32), ("obj", c_uint32), ("how", c_uint32), ("lo", c_int32), ("hi", c_int32)]


class DICONDITION(C.Structure):
    _fields_ = [("offset", c_int32), ("pos", c_int32), ("neg", c_int32), ("possat", c_uint32), ("negsat", c_uint32), ("dead", c_int32)]


class DIEFFECT(C.Structure):
    _fields_ = [("size", c_uint32), ("flags", c_uint32), ("duration", c_uint32), ("sample", c_uint32), ("gain", c_uint32),
                ("trigger", c_uint32), ("repeat", c_uint32), ("n", c_uint32), ("axes", POINTER(c_uint32)),
                ("direction", POINTER(c_int32)), ("envelope", c_void_p), ("cb", c_uint32), ("params", c_void_p), ("delay", c_uint32)]


class DIDev:
    """One DirectInput device with a data format of its own parts."""

    def __init__(self, ptr, inst):
        self.ptr, self.name = ptr, inst.product_name.strip("\0 ") or inst.name
        self.usb = usb(inst.product.a & 0xFFFF, inst.product.a >> 16)
        self.type = inst.type
        self.caps = DICAPS(size=sizeof(DICAPS))
        must(call(ptr, 3, byref(self.caps), types=[c_void_p]), "GetCapabilities")
        parts = []

        def each(o, _ref):
            t = o.contents
            if t.type & 0x1F and not t.type & 0x80:             # an axis, a button or a cross, with data
                parts.append((t.type, t.name, t.page, t.usage))
            return 1
        cb = C.WINFUNCTYPE(C.c_int, POINTER(DIOBJECT), c_void_p)(each)
        must(call(ptr, 4, cb, None, 0, types=[c_void_p, c_void_p, c_uint32]), "EnumObjects")
        big = [p for p in parts if p[0] & 0x13]                 # axes and crosses: 4 bytes each, then the buttons
        small = [p for p in parts if p[0] & 0x0C and not p[0] & 0x13][:128]
        self.fields = [(i * 4, *p) for i, p in enumerate(big)] + [(len(big) * 4 + i, *p) for i, p in enumerate(small)]
        self.bytes = (len(big) * 4 + len(small) + 3) & ~3
        rows = (DIFIELD * len(self.fields))(*[DIFIELD(None, ofs, t & 0xFFFFFF, 0) for ofs, t, *_ in self.fields])
        self.format = DIFORMAT(sizeof(DIFORMAT), sizeof(DIFIELD), 1, self.bytes, len(rows), rows)
        must(call(ptr, 11, byref(self.format), types=[c_void_p]), "SetDataFormat")

    def prop(self, number: int, obj: int = 0, how: int = 0, two: bool = False):
        p = DIPROP(24 if two else 20, 16, obj, how)
        hr = call(self.ptr, 5, c_void_p(number), byref(p), types=[c_void_p, c_void_p])
        return None if hr < 0 else ((p.lo, p.hi) if two else p.lo)

    def acquire(self, hwnd, exclusive: bool) -> int:
        call(self.ptr, 8)
        hr = call(self.ptr, 13, hwnd, (1 if exclusive else 2) | 8, types=[c_void_p, c_uint32])     # 8 = also in the background
        return hr if hr < 0 else call(self.ptr, 7)

    def state(self) -> dict | None:
        call(self.ptr, 25)
        buf = (c_uint8 * self.bytes)()
        if call(self.ptr, 9, self.bytes, buf, types=[c_uint32, c_void_p]) < 0:
            call(self.ptr, 7)
            return None
        raw, out, b = bytes(buf), {}, 0
        for ofs, t, name, page, usage in self.fields:
            if t & 0x03:
                out[f"{name} [{page}:{usage:02X}]"] = int.from_bytes(raw[ofs:ofs + 4], "little", signed=True)
            elif t & 0x10:
                v = int.from_bytes(raw[ofs:ofs + 4], "little")
                out["cross"] = -1 if v & 0xFFFF == 0xFFFF else v // 100
            else:
                b += 1
                out[f"button {b}"] = raw[ofs] >> 7
        return out

    def words(self) -> list[str]:
        c = self.caps
        kinds = {0x14: "joystick", 0x15: "gamepad", 0x16: "driving wheel", 0x17: "flight", 0x18: "first person"}
        out = [f"  {self.usb} \"{self.name}\": kind {kinds.get(c.type & 0xFF, hex(c.type & 0xFF))}/{c.type >> 8 & 0xFF}, {c.axes} axes, "
               f"{c.buttons} buttons, {c.povs} cross, force feedback {'YES' if c.flags & 0x100 else 'no'} (flags 0x{c.flags:X})"]
        out += [f"    axis \"{name}\" [{page}:{usage:02X}] range {self.prop(4, t & 0xFFFFFF, 2, True)}, device's own numbers "
                f"{self.prop(19, t & 0xFFFFFF, 2, True)}, can push: {'YES' if t & 0x01000000 else 'no'}"
                for _ofs, t, name, page, usage in self.fields if t & 3]
        return out


class DirectInput(Way):
    key, title = "dinput", "DirectInput"
    GAME = 4

    def open(self):
        self.di = c_void_p()
        d = dll("dinput8.dll")
        must(d.DirectInput8Create(c_void_p(module()), c_uint32(0x0800), byref(GUID.of("BF798031-483A-4DA2-AA99-5D64ED369700")),
                                  byref(self.di), None), "DirectInput8Create")
        self.hwnd = hidden_window()
        self.devs: list[DIDev] = []
        self.scan()

    def scan(self):
        for d in self.devs:
            call(d.ptr, 8)
            release(d.ptr)
        self.devs, found = [], []

        def each(i, _ref):
            keep = DIDEVICEINSTANCE()
            C.memmove(byref(keep), i, sizeof(keep))
            found.append(keep)
            return 1
        cb = C.WINFUNCTYPE(C.c_int, POINTER(DIDEVICEINSTANCE), c_void_p)(each)
        must(call(self.di, 4, self.GAME, cb, None, 1, types=[c_uint32, c_void_p, c_void_p, c_uint32]), "EnumDevices")
        self.about = []
        for inst in found:
            p = c_void_p()
            try:
                must(call(self.di, 3, byref(inst.instance), byref(p), None, types=[c_void_p] * 3), "CreateDevice")
                d = DIDev(p, inst)
                hr = d.acquire(self.hwnd, False)
                self.about += d.words() + ([] if hr >= 0 else [f"    could not be taken (0x{hr & 0xFFFFFFFF:08X})"])
                self.devs.append(d)
            except No as why:
                self.about.append(f"  \"{inst.product_name}\": {why}")
                release(p)
        self.names = [f"{d.usb}" for d in self.devs]

    def read(self):
        out, there = {}, []
        for i, d in enumerate(self.devs):
            s = d.state()
            if s is not None:
                there.append(d.usb)
                out.update({f"{i + 1} {d.usb} / {k}": v for k, v in s.items()})
        self.names = there
        return out

    # the light pull to the middle

    def pull(self, share: float = 0.25, seconds: float = 10.0) -> "Pull":
        """A soft spring to the middle on the first axis that can push. It ends by itself after ``seconds``."""
        for d in self.devs:
            axis = next((ofs for ofs, t, *_ in d.fields if t & 3 and t & 0x01000000), None)
            if axis is not None and d.caps.flags & 0x100:
                return Pull(self, d, axis, share, seconds)
        raise No("DirectInput shows no device with a motor")


class Pull:
    def __init__(self, way, dev, axis, share, seconds):
        self.way, self.dev, self.ptr, self.said = way, dev, c_void_p(), []
        try:
            must(dev.acquire(way.hwnd, True), "Taking the wheel for this program alone")
            self.said.append(f"the driver's own centring (autocenter) was {dev.prop(9)}")
            n = int(10000 * min(share, 0.3))
            cond = DICONDITION(0, n, n, n, n, 0)
            axes, way_ = (c_uint32 * 1)(axis), (c_int32 * 1)(0)
            for command in (0x01, 0x10):                       # forget old effects, motor on
                hr = call(dev.ptr, 22, command, types=[c_uint32])
                self.said.append(f"motor command 0x{command:02X}: 0x{hr & 0xFFFFFFFF:08X}")
            e = DIEFFECT(sizeof(DIEFFECT), 0x12, int(seconds * 1e6), 0, 10000, 0xFFFFFFFF, 0, 1, axes, way_, None,
                         sizeof(cond), C.cast(byref(cond), c_void_p), 0)              # 0x12 = by place in our format, cartesian
            must(call(dev.ptr, 18, byref(GUID.of("13541C27-8E33-11D0-9AD0-00A0C9A06E35")), byref(e), byref(self.ptr), None,
                      types=[c_void_p] * 4), "Making the spring")
            must(call(self.ptr, 7, 1, 0, types=[c_uint32, c_uint32]), "Starting the spring")
            self.said.append(f"spring started at {n / 100:.0f} %")
        except No:
            self.stop()
            raise

    def stop(self):
        if self.ptr:
            call(self.ptr, 8)
            call(self.ptr, 11)
            release(self.ptr)
            self.ptr = c_void_p()
        self.dev.acquire(self.way.hwnd, False)


# ---------------------------------------------------------------- Windows.Gaming.Input

class Wheels(Way):
    key, title = "wgi", "Windows.Gaming.Input"

    class READING(C.Structure):
        _fields_ = [("time", c_uint64), ("buttons", c_uint32), ("gear", c_int32)] + [
            (n, c_double) for n in ("wheel", "throttle", "brake", "clutch", "handbrake")]

    def open(self):
        self.base = b = dll("combase.dll")
        b.WindowsGetStringRawBuffer.restype = c_void_p
        b.RoInitialize(1)                        # "already set otherwise" is fine
        self.wheel_list = self._factory("RacingWheel", "3AC12CD5-581B-4936-9F94-69F1E6514C7D")
        self.raw_list = self._factory("RawGameController", "EB8D0792-E95A-4B19-AFC7-0A59F8BF759E")
        self.wheels, self.raws = [], []
        self.scan()

    def _factory(self, name, iid):
        name, h, p = "Windows.Gaming.Input." + name, c_void_p(), c_void_p()
        must(self.base.WindowsCreateString(C.c_wchar_p(name), c_uint32(len(name)), byref(h)), "WindowsCreateString")
        try:
            must(self.base.RoGetActivationFactory(h, byref(GUID.of(iid)), byref(p)), name)
        finally:
            self.base.WindowsDeleteString(h)
        return p

    def _items(self, statics) -> list:
        """The list both classes hold: function 10 of their statics, a vector view (GetAt 6, Size 7)."""
        view, n, out = c_void_p(), c_uint32(), []
        must(call(statics, 10, byref(view), types=[c_void_p]), "The list of devices")
        call(view, 7, byref(n), types=[c_void_p])
        for i in range(n.value):
            p = c_void_p()
            if call(view, 6, i, byref(p), types=[c_uint32, c_void_p]) >= 0 and p:
                out.append(p)
        release(view)
        return out

    @staticmethod
    def _get(p, index, kind):
        v = kind()
        return v.value if call(p, index, byref(v), types=[c_void_p]) >= 0 else None

    def scan(self):
        for p in [w for w, _ in self.wheels] + [r[0] for r in self.raws]:
            release(p)
        self.about, self.wheels, self.raws = [], [], []
        for i, p in enumerate(self._items(self.wheel_list)):
            motor = c_void_p()
            call(p, 11, byref(motor), types=[c_void_p])
            self.wheels.append((p, f"wheel {i + 1}"))
            self.about.append(f"  as a RACING WHEEL {i + 1}: largest angle {self._get(p, 10, c_double)}, clutch {self._get(p, 6, c_uint8)}, "
                              f"handbrake {self._get(p, 7, c_uint8)}, gear lever {self._get(p, 8, c_uint8)}, motor {'YES' if motor else 'no'}")
            release(motor)
        for i, p in enumerate(self._items(self.raw_list)):
            axes, buttons, crosses = (self._get(p, k, c_int32) or 0 for k in (6, 7, 11))
            name = f"{i + 1} {usb(self._get(p, 10, c_uint16) or 0, self._get(p, 9, c_uint16) or 0)}"
            self.raws.append((p, name, axes, buttons, crosses))
            self.about.append(f"  {name} \"{self._name(p)}\": {axes} axes, {buttons} buttons, {crosses} cross")
        self.names = [n for _p, n in self.wheels] + [r[1] for r in self.raws]

    def _name(self, p) -> str:
        two, h = c_void_p(), c_void_p()
        if call(p, 0, byref(GUID.of("43C0C035-BB73-4756-A787-3ED6BEA617BD")), byref(two), types=[c_void_p] * 2) < 0:
            return "?"
        call(two, 8, byref(h), types=[c_void_p])
        text = C.wstring_at(self.base.WindowsGetStringRawBuffer(h, None)) if h else ""
        self.base.WindowsDeleteString(h)
        release(two)
        return text

    def read(self):
        if self._count() != (len(self.wheels), len(self.raws)):  # the lists fill in by themselves, a moment after the start
            self.scan()
        out = {}
        for p, name in self.wheels:
            r = self.READING()
            if call(p, 13, byref(r), types=[c_void_p]) >= 0:
                out.update({f"{name} / {k}": round(getattr(r, k), 5) for k in ("wheel", "throttle", "brake", "clutch", "handbrake")})
                out[f"{name} / gear"] = r.gear
                names = ["previous gear", "next gear", "cross up", "cross down", "cross left", "cross right"]
                out.update({f"{name} / {names[b] if b < 6 else f'button {b - 5}'}": r.buttons >> b & 1 for b in range(22)})
        for p, name, axes, buttons, crosses in self.raws:
            a, b, s, t = (c_double * max(1, axes))(), (c_uint8 * max(1, buttons))(), (c_int32 * max(1, crosses))(), c_uint64()
            if call(p, 13, buttons, b, crosses, s, axes, a, byref(t), types=[c_uint32, c_void_p] * 3 + [c_void_p]) >= 0:
                out.update({f"{name} / axis {i + 1}": round(a[i], 5) for i in range(axes)})
                out.update({f"{name} / button {i + 1}": int(b[i]) for i in range(buttons)})
                out.update({f"{name} / cross {i + 1}": s[i] for i in range(crosses)})
        return out

    def _count(self) -> tuple:
        out = []
        for statics in (self.wheel_list, self.raw_list):
            view, n = c_void_p(), c_uint32()
            call(statics, 10, byref(view), types=[c_void_p])
            if view:
                call(view, 7, byref(n), types=[c_void_p])
                release(view)
            out.append(n.value)
        return tuple(out)


# ---------------------------------------------------------------- GameInput

class GameInput(Way):
    key, title = "gameinput", "GameInput (Microsoft's newest)"

    class WHEEL(C.Structure):
        _fields_ = [("buttons", c_uint32), ("gear", c_int32)] + [(n, c_float) for n in ("wheel", "throttle", "brake", "clutch", "handbrake")]

    def open(self):
        d, made, self.gi = dll("gameinput.dll"), c_void_p(), c_void_p()
        try:
            make = d.GameInputCreate
        except AttributeError:
            raise No("gameinput.dll has no GameInputCreate") from None
        must(make(byref(made)), "GameInputCreate")
        hr = call(made, 0, byref(GUID.of("11BE2A7E-4254-445A-9C09-FFC40F006918")), byref(self.gi), types=[c_void_p] * 2)
        release(made)
        must(hr, "Asking GameInput for its first version")       # never call by a table of another version
        self.about = ["  opened"]
        self.told: set = set()

    def _reading(self, kind):
        r = c_void_p()
        return r if call(self.gi, 4, kind, None, byref(r), types=[c_uint32, c_void_p, c_void_p]) >= 0 and r else None

    def _device(self, r) -> str:
        d = c_void_p()
        call(r, 6, byref(d), types=[c_void_p], res=None)
        if not d:
            return "?"
        info = C.cast(call(d, 3, res=c_void_p), POINTER(c_uint8 * 148)).contents
        raw = bytes(info)
        release(d)
        n16, n32 = (lambda o: int.from_bytes(raw[o:o + 2], "little")), (lambda o: int.from_bytes(raw[o:o + 4], "little"))
        name = usb(n16(4), n16(6))
        if name not in self.told:
            self.told.add(name)
            self.about.append(f"  {name}: kinds 0x{n32(104):X}{' = a RACING WHEEL' if n32(104) & 0x80000 else ''}, {n32(124)} axes, "
                              f"{n32(128)} buttons, {n32(132)} cross, {n32(144)} motors")
        return name

    def read(self):
        out, names = {}, []
        r = self._reading(0x80000)
        if r:
            s = self.WHEEL()
            names.append(name := "wheel " + self._device(r))
            if call(r, 23, byref(s), types=[c_void_p], res=c_uint8):
                out.update({f"{name} / {k}": round(getattr(s, k), 5) for k in ("wheel", "throttle", "brake", "clutch", "handbrake")})
                out[f"{name} / gear"] = s.gear
                out.update({f"{name} / bit {b}": s.buttons >> b & 1 for b in range(32)})
            release(r)
        r = self._reading(0x0E)
        if r:
            names.append(name := self._device(r))
            na, nb, ns = (min(128, call(r, k, res=c_uint32)) for k in (8, 10, 12))
            a, b, s = (c_float * max(1, na))(), (c_uint8 * max(1, nb))(), (c_int32 * max(1, ns))()
            for index, n, buf in ((9, na, a), (11, nb, b), (13, ns, s)):
                call(r, index, n, buf, types=[c_uint32, c_void_p], res=c_uint32)
            out.update({f"{name} / axis {i + 1}": round(a[i], 5) for i in range(na)})
            out.update({f"{name} / button {i + 1}": int(b[i]) for i in range(nb)})
            out.update({f"{name} / cross {i + 1}": s[i] for i in range(ns)})
            release(r)
        self.names = names
        return out


ALL = (DirectInput, Wheels, GameInput, WinMM, XInput)


# ---------------------------------------------------------------- helpers

def module():
    k = C.WinDLL("kernel32")
    k.GetModuleHandleW.restype = c_void_p
    return k.GetModuleHandleW(None)


def hidden_window():
    """A window of our own, never shown: DirectInput wants one, and Blender's come and go."""
    u = C.WinDLL("user32")
    u.CreateWindowExW.restype = c_void_p
    u.CreateWindowExW.argtypes = [c_uint32, C.c_wchar_p, C.c_wchar_p, c_uint32] + [C.c_int] * 4 + [c_void_p] * 4
    h = u.CreateWindowExW(0, "STATIC", "Fresing wheel test", 0, 0, 0, 1, 1, None, None, module(), None)
    if not h:
        raise No("no window could be made")
    return h


def plugged_in() -> list[str]:
    """What Windows lists as game devices and as Logitech devices, by name and USB number only."""
    out = []

    class ROW(C.Structure):
        _fields_ = [("handle", c_void_p), ("type", c_uint32)]

    class INFO(C.Structure):
        _fields_ = [("size", c_uint32), ("type", c_uint32), ("vid", c_uint32), ("pid", c_uint32), ("ver", c_uint32),
                    ("page", c_uint16), ("usage", c_uint16), ("rest", c_uint32 * 2)]
    u, n = C.WinDLL("user32"), c_uint32()
    u.GetRawInputDeviceInfoW.argtypes = [c_void_p, c_uint32, c_void_p, c_void_p]
    u.GetRawInputDeviceList(None, byref(n), sizeof(ROW))
    rows = (ROW * (n.value + 8))()
    n = c_uint32(len(rows))
    got = u.GetRawInputDeviceList(rows, byref(n), sizeof(ROW))
    for row in rows[:max(0, C.c_int(got).value)]:
        i, size = INFO(size=sizeof(INFO)), c_uint32(sizeof(INFO))
        if row.type == 2 and C.c_int(u.GetRawInputDeviceInfoW(row.handle, 0x2000000B, byref(i), byref(size))).value > 0:
            if i.vid == 0x046D or (i.page == 1 and i.usage in (4, 5, 8)) or i.page == 2:
                out.append(f"  raw input: {usb(i.vid, i.pid)} page {i.page} usage {i.usage}")
    script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_046D' } "
              "| ForEach-Object { ($_.InstanceId -replace '^(.*?VID_046D&PID_[0-9A-Fa-f]{4}).*$','$1') + ' | ' + $_.Class + ' | ' + "
              "$_.FriendlyName + ' | ' + $_.Status }")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, timeout=60,
                           creationflags=NO_WINDOW)
        out += [f"  Logitech: {t.strip()}" for t in r.stdout.decode("utf-8", "replace").splitlines() if t.strip()]
    except (OSError, subprocess.TimeoutExpired) as e:
        out.append(f"  (the list of Logitech devices could not be asked: {type(e).__name__})")
    return out or ["  nothing"]


def running() -> list[str]:
    """Are the programs that get between a wheel and an app running? Only these names are looked for."""
    want = {"lghub.exe": "Logitech G HUB", "lghub_agent.exe": "Logitech G HUB (agent)", "lcore.exe": "Logitech Gaming Software",
            "steam.exe": "Steam"}
    try:
        r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, timeout=30, creationflags=NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired):
        return ["  not known"]
    there = {line.split(b'","')[0].strip(b'"').decode("ascii", "replace").lower() for line in r.stdout.splitlines()}
    return [f"  {name}: {'running' if exe in there else 'not running'}" for exe, name in want.items()]
