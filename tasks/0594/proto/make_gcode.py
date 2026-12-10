"""Task 0594 prototype: the invented part's G-code (LinuxCNC style, the app's reader). Work zero = the block's top
centre in the vise; the program starts and ends at the load position (the tool 250 mm right of the block, 340 above
it – the mill's CAD pose, where the robot loads). A pocket 40 x 40 x 6 (corners R5 from the Ø10 end mill) in two
levels and four holes Ø10 x 12 (G81). Invented feeds for aluminium."""
import os
import sys

LOAD = (250.0, 0.0, 340.0)


def program() -> str:
    out = ["%", "(INVENTED TEST PART - TASK 0594: POCKET 40 X 40 X 6, FOUR HOLES D10)", "G21 G90 G17 G54 G94",
           "S9000 M3", "G0 X0 Y0", "G0 Z5"]
    for z in (-3.0, -6.0):
        out += [f"G1 Z{z:.1f} F300"]
        for h in (5.0, 10.0, 15.0):
            out += [f"G1 X{h:.1f} Y{-h:.1f} F1800", f"G1 Y{h:.1f}", f"G1 X{-h:.1f}", f"G1 Y{-h:.1f}", f"G1 X{h:.1f}"]
        out += ["G1 X0 Y0", "G0 Z5"]
    out += ["G0 X30 Y30", "G98 G81 X30 Y30 Z-12 R2 F600", "X-30", "Y-30", "X30", "G80"]
    out += [f"G0 Z{LOAD[2]:.1f}", f"G0 X{LOAD[0]:.1f} Y{LOAD[1]:.1f}", "M5", "M30", "%"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "program", "part.ngc")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(program())
    print(path)
