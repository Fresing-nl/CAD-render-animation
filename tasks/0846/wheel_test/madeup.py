"""A made-up wheel to look at the guided window without one (WHEEL_TEST_MADEUP=1). Not in the owner's zip."""
import math
import time

from ways import Way


class Wheel(Way):
    key, title = "madeup", "A made-up wheel"

    def open(self): ...

    def scan(self):
        self.names, self.about = ["046D:C262"], ["  046D:C262 \"Made up\""]

    def __init__(self):
        super().__init__()
        self.scan()
        self.t0 = time.time()

    def read(self):
        t = time.time() - self.t0
        return {"1 046D:C262 / Wheel axis [1:30]": int(32768 + 32000 * math.sin(t)),
                "1 046D:C262 / button 5": int(t % 2 > 1)}
