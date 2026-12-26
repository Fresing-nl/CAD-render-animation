"""The kinds of rail vehicle (task 0905a): locomotives, goods wagons, coaches, metro cars and trams. All of them are put together from modules:
``train_frame.py`` ``train_space.py`` and the folders ``trains/`` ``trains_plain/``; several behind one another: ``consist.py``."""
from . import train_frame

KINDS = train_frame.kinds()
