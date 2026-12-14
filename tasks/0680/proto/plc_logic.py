"""Task 0680 prototype: the tiny "PLC program" – plain Python, no Siemens software, no Blender.

It stands in for the program a PLC company writes in TIA Portal. One call of ``Program.cycle(inp, dt)`` = one PLC scan
(OB1 / a cyclic interrupt): read the inputs, work out the outputs. The SAME class runs in two places:

* inside ``plc_server.py`` – an OPC UA test server, the way PLCSIM Advanced would hold the real program (mode "PLC");
* inside the simulator itself (``sim_bpy.py --logic own``) – the "no PLC" demo of a laptop with no Siemens software.

The split is the virtual-commissioning one: the PLC decides **speeds and lamps**; the MODEL moves the axes and reports
back **encoders and limit switches** (sensors). So the PLC never sees a position it did not get from a sensor.

Inputs (what the simulator writes; on a real PLC: the panel's buttons, the drives' encoders, the switches):
  Start, Stop, Reset                      BOOL  momentary buttons (TRUE while held)
  EStop_OK                                BOOL  the emergency stop's NC contact: TRUE = not pressed
  Jog1_Pos, Jog1_Neg … Jog3_Pos, Jog3_Neg BOOL  jog buttons / a joystick's direction (held)
  Joy1 … Joy3                             REAL  a joystick's deflection −1 … +1 (0 = centre); used when no jog button
  Enc1 … Enc3                             REAL  the axes' encoder values (mm or deg) – the model's own positions
  LS1_Min, LS1_Max … LS3_Min, LS3_Max     BOOL  limit switches (TRUE = the switch is hit) – worked out by the model
  Probe_Seq                               DINT  diagnostics: the panel's press number, copied to Probe_Echo (latency)
Outputs (what the simulator reads):
  Ready, Running, Fault                   BOOL  lamps
  Speed1 … Speed3                         REAL  speed set-points to the drives (mm/s or deg/s, signed)
  Brake1_Open … Brake3_Open               BOOL  the brakes (open = may move)
  Probe_Echo                              DINT  the newest Probe_Seq this program has seen
  Msg                                     INT   0 ok, 1 E-stop, 2 limit, 3 not started, 4 jog both ways
"""
from __future__ import annotations

from dataclasses import dataclass, field

AXES = (1, 2, 3)
INPUTS_BOOL = (["Start", "Stop", "Reset", "EStop_OK"] + [f"Jog{a}_{d}" for a in AXES for d in ("Pos", "Neg")]
               + [f"LS{a}_{e}" for a in AXES for e in ("Min", "Max")])
INPUTS_REAL = [f"Joy{a}" for a in AXES] + [f"Enc{a}" for a in AXES]
INPUTS_DINT = ["Probe_Seq"]
OUTPUTS_BOOL = ["Ready", "Running", "Fault"] + [f"Brake{a}_Open" for a in AXES]
OUTPUTS_REAL = [f"Speed{a}" for a in AXES]
OUTPUTS_INT = ["Msg"]
OUTPUTS_DINT = ["Probe_Echo"]


@dataclass
class Axis:
    """The program's settings for one axis (would be a UDT in TIA Portal)."""
    name: str
    v_jog: float           # speed at full jog (unit/s)
    ramp: float            # the set-point's ramp (unit/s²) – the PLC ramps; the drive model follows with its own lag
    soft_min: float        # software limits on the encoder value (the PLC stops before the switch)
    soft_max: float


@dataclass
class Program:
    axes: dict = field(default_factory=dict)
    running: bool = False
    fault: bool = False
    speeds: dict = field(default_factory=lambda: {a: 0.0 for a in AXES})
    echo: int = 0
    msg: int = 3
    scans: int = 0

    @staticmethod
    def default(model: str = "gantry") -> "Program":
        if model == "crane":       # 1 = boom luff (deg), 2 = trolley (mm), 3 = hoist rope (mm paid out)
            ax = {1: Axis("Boom", 4.0, 8.0, -5.0, 35.0), 2: Axis("Trolley", 600.0, 400.0, 0.0, 3400.0),
                  3: Axis("Hoist", 400.0, 600.0, 500.0, 6000.0)}
        else:                      # the gantry: X, Y, Z (mm)
            ax = {1: Axis("X", 400.0, 1500.0, -900.0, 900.0), 2: Axis("Y", 400.0, 1500.0, -600.0, 600.0),
                  3: Axis("Z", 200.0, 1500.0, -400.0, 50.0)}
        return Program(axes=ax)

    def cycle(self, i: dict, dt: float) -> dict:
        """One scan. ``i`` = the inputs (missing ones count as FALSE / 0, E-stop missing = pressed)."""
        self.scans += 1
        self.echo = int(i.get("Probe_Seq", 0))
        estop_ok = bool(i.get("EStop_OK", False))
        if not estop_ok:
            self.fault, self.running, self.msg = True, False, 1
        if i.get("Reset") and estop_ok:
            self.fault = False
            self.msg = 3 if not self.running else 0
        if i.get("Start") and estop_ok and not self.fault:
            self.running, self.msg = True, 0
        if i.get("Stop"):
            self.running = False
            self.msg = 3 if not self.fault else self.msg
        out = {}
        for a in AXES:
            ax = self.axes[a]
            pos, neg = bool(i.get(f"Jog{a}_Pos")), bool(i.get(f"Jog{a}_Neg"))
            want = 0.0
            if pos and neg:
                self.msg = 4
            elif pos or neg:
                want = ax.v_jog if pos else -ax.v_jog
            elif abs(float(i.get(f"Joy{a}", 0.0))) > 0.05:                   # a joystick: speed by deflection
                want = ax.v_jog * max(-1.0, min(1.0, float(i.get(f"Joy{a}", 0.0))))
            enc = float(i.get(f"Enc{a}", 0.0))
            if want > 0 and (i.get(f"LS{a}_Max") or enc >= ax.soft_max):
                want, self.msg = 0.0, 2
            if want < 0 and (i.get(f"LS{a}_Min") or enc <= ax.soft_min):
                want, self.msg = 0.0, 2
            if not self.running or self.fault:
                want = 0.0
            s = self.speeds[a]
            if self.fault:                          # E-stop: the set-point drops at once (the drive brakes on its own)
                s = 0.0
            else:
                step = ax.ramp * dt
                s += max(-step, min(step, want - s))
                if want == 0.0 and abs(s) < step:   # stopped
                    s = 0.0
                hit_max = i.get(f"LS{a}_Max") and s > 0
                hit_min = i.get(f"LS{a}_Min") and s < 0
                if hit_max or hit_min:              # a hit switch: the set-point drops at once in that direction
                    s = 0.0
            self.speeds[a] = s
            out[f"Speed{a}"] = s
            out[f"Brake{a}_Open"] = self.running and not self.fault and (abs(s) > 0 or want != 0.0)
        out.update(Ready=estop_ok and not self.fault, Running=self.running, Fault=self.fault, Msg=self.msg,
                   Probe_Echo=self.echo)
        return out


MESSAGES = {0: "Running", 1: "Emergency stop – release it, then Reset", 2: "Limit reached", 3: "Press Start",
            4: "Both directions pressed"}
