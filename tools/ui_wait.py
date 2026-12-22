"""Real-app tests: wait for the thing itself, not for a fixed time (task 0791).

A step of a ``ui_test_*.py`` script returns the seconds to the next step. Blender counts those **from the moment the
step began**, so the step's own work eats them: two screenshots on a slow runner without a graphics card leave 0.4 s of
"1.0", one of 0.8 s leaves nothing. The next step then runs in the same round as the app's own timer, before the
window was drawn once, and finds "nothing happened". A step that needs something the app does later asks for it:

    @step
    def s_on():
        if ui_wait.more("the pill is drawn", lambda: B().DRAWN["pill"] > 0):
            return "again"                       # the driver asks this step again in ui_wait.AGAIN s
        check("... and the pill is drawn", B().DRAWN["pill"] > 0)

The check itself stays, and a wait that ends without the thing fails the test by itself (``ci_real_app.judge`` looks for
its line): a switch whose slide never came to rest passed every other check, 20 s later. END is no
measured limit of the app: it only keeps a real fault from hanging the test (the slowest seen came within 2 s)."""

from __future__ import annotations

import time

AGAIN = 0.1            # s between two looks; Blender handles its events and draws in between
END = 20.0             # s: past this it is not coming
_SINCE: dict = {}      # what -> when this wait began


def more(what: str, ready, end: float = END, clock=time.monotonic) -> bool:
    """True = not there yet, look again; False = there, or past ``end`` (a failure of its own)."""
    t0 = _SINCE.setdefault(what, clock())
    ok = bool(ready())
    took = clock() - t0
    if not ok and took < end:
        return True
    del _SINCE[what]
    if not ok:
        print(f"[UITEST] FAIL waited {took:.1f} s for: {what} - it never came", flush=True)
    elif took > 1.0:
        print(f"[UITEST] waited {took:.1f} s for: {what}", flush=True)
    return False
