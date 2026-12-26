"""stub"""
import numpy as np
from . import gear_hardware as HW


def trolley():
    m = HW.crisp(HW.turned([(0, 0), (.3, 0), (.3, .9), (0, .9)], 32, 0))
    return m
