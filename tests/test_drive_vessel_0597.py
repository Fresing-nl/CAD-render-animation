"""Study 0597's own tests of its ship, run on the app's drive core instead of the study's stand-in (task 0846a): the ship's file
and the tests are the study's, unchanged (``tests/drive_vessel_0597.py`` says what lies between them)."""

import drive_vessel_0597

_tests = drive_vessel_0597.load()[2]
globals().update({k: v for k, v in vars(_tests).items() if k.startswith("test_")})
