"""stub"""
from . import gear_hardware as HW


def shackle(pin, jaw, inside, bar_d, style="bow", pin_kind="safety"):
    m = HW.shackle.__wrapped__.__wrapped__(pin, jaw * 1.0, inside, bar_d, style, pin_kind, 1)
    return m
