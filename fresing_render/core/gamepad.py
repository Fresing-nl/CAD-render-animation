"""Game controllers on Windows, read with nothing installed (task 0846e): XInput through ``ctypes``. No Blender.

Blender 5.2.3 has no event for a controller. Windows' own ``xinput1_4.dll`` (Windows 8 and newer) reads every controller that
speaks XInput, up to four, with one call that returns at once: ``XInputGetState``. The drive asks it from its timer.

- ``Pads().look()`` -> [(``Pad``, its raw numbers)] of the controllers that are there now. A controller is a **device** as
  ``drive_controls`` describes one: ``name``, ``kind`` "pad", ``key`` (what the user set is kept under it), ``id`` (this one of
  them), ``parts`` (what it has, in words). Nothing here says what a stick does: that is ``drive_devices``.
- Raw numbers: a stick -1 … 1 (+ = right, up), a trigger 0 … 1, a button 0 or 1.
- Asking for a controller that is not there is slow on some PCs (Windows looks for new hardware), so an empty place is asked
  only now and then: one of them every ``EMPTY_S``.
- Not Windows, no such DLL, a call that fails: no controllers and ``why`` in words. Never an error.

Not read: a steering wheel or a flight stick that is not an XInput device (task 0846f), vibration, the battery.
"""

from __future__ import annotations

import ctypes
import sys
import time

from .drive_devices import Part

SLOTS = 4
EMPTY_S = 0.5                                # s between two looks at an empty place
STALE_S = 3.0                                # s without a look: all places are asked at once
DLLS = ("xinput1_4.dll", "xinput9_1_0.dll")  # Windows 8 and newer have the first, the second is older
SYSTEM32 = 0x00000800                        # LOAD_LIBRARY_SEARCH_SYSTEM32: never a DLL of that name from another folder
OK, NOT_THERE = 0, 1167                      # ERROR_SUCCESS, ERROR_DEVICE_NOT_CONNECTED
STICK, TRIGGER = 32767.0, 255.0

BUTTONS = {"up": 0x0001, "down": 0x0002, "left": 0x0004, "right": 0x0008, "start": 0x0010, "back": 0x0020,
           "left_stick": 0x0040, "right_stick": 0x0080, "left_bumper": 0x0100, "right_bumper": 0x0200,
           "a": 0x1000, "b": 0x2000, "x": 0x4000, "y": 0x8000}

PARTS = (Part("left_x", "Left stick", "right", "left"), Part("left_y", "Left stick", "up", "down"),
         Part("right_x", "Right stick", "right", "left"), Part("right_y", "Right stick", "up", "down"),
         Part("right_trigger", "Right trigger"), Part("left_trigger", "Left trigger"),
         Part("right_bumper", "Right bumper"), Part("left_bumper", "Left bumper"),
         Part("a", "A"), Part("b", "B"), Part("x", "X"), Part("y", "Y"),
         Part("up", "Cross up"), Part("down", "Cross down"), Part("left", "Cross left"), Part("right", "Cross right"),
         Part("left_stick", "Left stick pressed"), Part("right_stick", "Right stick pressed"),
         Part("back", "View button"), Part("start", "Menu button"))


class GAMEPAD(ctypes.Structure):             # XINPUT_GAMEPAD, 12 bytes
    _fields_ = [("wButtons", ctypes.c_uint16), ("bLeftTrigger", ctypes.c_uint8), ("bRightTrigger", ctypes.c_uint8),
                ("sThumbLX", ctypes.c_int16), ("sThumbLY", ctypes.c_int16),
                ("sThumbRX", ctypes.c_int16), ("sThumbRY", ctypes.c_int16)]


class STATE(ctypes.Structure):               # XINPUT_STATE, 16 bytes
    _fields_ = [("dwPacketNumber", ctypes.c_uint32), ("Gamepad", GAMEPAD)]


def open_dll() -> tuple:
    """(the DLL or None, its name or why there is none)."""
    if sys.platform != "win32":
        return None, "Controllers are read on Windows only"
    for name in DLLS:
        try:
            dll = ctypes.WinDLL(name, winmode=SYSTEM32)
            fn = dll.XInputGetState
        except (OSError, AttributeError):
            continue
        fn.argtypes = [ctypes.c_uint32, ctypes.POINTER(STATE)]
        fn.restype = ctypes.c_uint32
        return dll, name
    return None, "This Windows cannot read controllers (xinput1_4.dll is not there)"


def raw_of(g: GAMEPAD) -> dict:
    """The numbers of one state, by the names of ``PARTS``."""
    def stick(v):
        return max(-1.0, v / STICK)
    out = {"left_x": stick(g.sThumbLX), "left_y": stick(g.sThumbLY), "right_x": stick(g.sThumbRX), "right_y": stick(g.sThumbRY),
           "left_trigger": g.bLeftTrigger / TRIGGER, "right_trigger": g.bRightTrigger / TRIGGER}
    out.update({n: 1.0 if g.wButtons & bit else 0.0 for n, bit in BUTTONS.items()})
    return out


class Pad:
    """One controller: its place at Windows is its name."""
    kind = key = "pad"
    parts = PARTS

    def __init__(self, slot: int):
        self.slot, self.id, self.name = slot, f"pad {slot + 1}", f"Controller {slot + 1}"


class Pads:
    """Every XInput controller. ``dll`` and ``clock`` are given by tests; the DLL is opened at the first look."""

    def __init__(self, dll=None, clock=time.monotonic):
        self.dll, self.clock = dll, clock
        self.said = "a test's" if dll is not None else ""         # the DLL's name, or why there is none
        self.pads = [Pad(i) for i in range(SLOTS)]
        self.there: set = set()
        self.asked = self.empty = None                             # when: the last look, the last empty place asked
        self.next = 0
        self.codes: dict = {}                                      # place -> what Windows answered last

    @property
    def why(self) -> str:
        """Why no controller can be read here, "" = they can."""
        self._open()
        return self.said if self.dll is None else ""

    def _open(self) -> None:
        if self.dll is None and not self.said:
            self.dll, self.said = open_dll()

    def state(self, slot: int) -> dict | None:
        """The raw numbers of the controller at a place, None = none there."""
        st = STATE()
        try:
            self.codes[slot] = code = int(self.dll.XInputGetState(slot, ctypes.byref(st)))
        except (OSError, ctypes.ArgumentError):                    # the driver gave up inside the call
            self.codes[slot] = code = -1
        return raw_of(st.Gamepad) if code == OK else None

    def look(self) -> list:
        self._open()
        if self.dll is None:
            return []
        now = self.clock()
        ask = set(self.there)
        empty = [i for i in range(SLOTS) if i not in ask]
        if self.asked is None or now - self.asked > STALE_S:
            ask |= set(empty)
            self.empty = now
        elif empty and now - self.empty >= EMPTY_S:
            i = min(empty, key=lambda k: (k - self.next) % SLOTS)
            ask.add(i)
            self.next, self.empty = (i + 1) % SLOTS, now
        self.asked = now
        out = []
        for i in sorted(ask):
            raw = self.state(i)
            if raw is None:
                self.there.discard(i)
            else:
                self.there.add(i)
                out.append((self.pads[i], raw))
        return out
