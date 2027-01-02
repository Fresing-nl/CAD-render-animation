"""Film review (1040d). Measurements in seconds from frame 1. No Blender or file access."""
from dataclasses import dataclass
import math

from . import shot_rules
from .words import plural


@dataclass(frozen=True)
class Rule:
    title: str
    unit: str
    limit: float
    advice: str
    below: bool = False


# Most important first. The reviewer's preference is a limit in the units shown here.
RULES = {
    "client": Rule("Client name", "matches", 1, "A private name may go out. Check the text before sharing."),
    "load": Rule("Unsupported load", "gap mm", 100, "The load appears to float. Check the hook and what stands below it."),
    "clash": Rule("Parts intersect", "depth mm", .01, "The parts pass through each other. Open Clash check at this moment."),
    "cable": Rule("Cable intersects", "depth mm", .01, "The cable passes through another part. Check its route."),
    "limit": Rule("Past a joint limit", "° or mm", .01, "The joint cannot reach that value. Check the target against its limits."),
    "behind": Rule("Part left behind", "gap mm", 150, "A neighbour stays behind as the group moves. Check which parts travel together."),
    "wheel": Rule("Wheel slides", "slip %", 25, "The wheel travels a different distance than it rolls. Check its radius and drive."),
    "hang": Rule("Wheel off ground", "gap mm", 80, "The tyre appears to float. Check ground contact."),
    "inside": Rule("Camera inside a part", "depth mm", 1, "The view goes through solid material. Move the camera path clear."),
    "ground": Rule("Camera below ground", "depth mm", 50, "The floor may block the view. Raise the camera path."),
    "hidden": Rule("Machine hidden", "hidden %", 95, "The subject is out of sight. Check visibility and the camera."),
    "missing": Rule("Missing pictures", "files", 1, "The film may be incomplete. Restore the pictures or render again."),
    "overlap": Rule("Steps overlap", "seconds", .02, "Two steps drive the same thing. Check their timing."),
    "outside": Rule("Label outside", "pixels", 1, "The label or its point leaves the picture. Change the framing."),
    "cover": Rule("Labels overlap", "area %", 5, "One label covers another. Separate them in time."),
    "short": Rule("Label too brief", "letters/s", 18, "There is little time to read. Shorten the words or allow more time."),
    "edge": Rule("Cut at the edge", "outside %", 3, "The machine may be cropped. Widen the shot if this is a whole view."),
    "small": Rule("Machine too small", "fill %", 20, "Detail is hard to see. Bring the camera closer.", True),
    "dark": Rule("Too dark", "black %", 90, "Little detail survives in shadow. Check the light and exposure."),
    "burnt": Rule("Burnt out", "white %", 95, "Bright areas lose detail. Check the light and exposure."),
    "tilt": Rule("Leaning horizon", "degrees", 5, "The floor looks tilted. Level the camera."),
    "fast": Rule("Fast camera", "degrees/s", 2 * 360 / shot_rules.orbit_seconds(360), "The view may be hard to follow. Slow the camera move."),
    "jump": Rule("Similar camera cut", "degrees", 25, "The cut can look like a jump. Change the viewing angle or shot size.", True),
    "jerk": Rule("Sudden start or stop", "° or mm/s", 25, "The speed changes abruptly. Try a smooth start and stop."),
    "end": Rule("End cut short", "hold s", .25, "There is little time to see the last pose. Increase Hold at end.", True),
    "pause": Rule("Nothing happens", "seconds", 4, "No step runs here. Shorten the wait if it is unintentional."),
    "open": Rule("Open notes", "notes", 1, "Someone is waiting for an answer. Open the Film list before sharing."),
    "draft": Rule("Draft settings", "quality 1–5", 3, "The picture may look rough. Check Quality before sending.", True),
}


@dataclass
class Remark:
    rule: str
    start: float
    end: float
    subject: str
    text: str
    step: int | None = None  # transient, only until the note has its lasting step link


class Report:
    def __init__(self, limits=None):
        self.limits = {k: r.limit for k, r in RULES.items()}
        self.limits.update(limits or {})
        self.rows = []
        self._last = {}

    def test(self, key, start, value, detail="", *, end=None, subject="", step=None, gap=0, unit=""):
        """One measurement. Only bridge consecutive samples of the same subject."""
        rule = RULES[key]
        limit = self.limits[key]
        if limit is None or not math.isfinite(value) or (value >= limit if rule.below else value < limit):
            return
        end = start if end is None else end
        identity = key, subject, step
        prev = self._last.get(identity)
        if prev and prev.start <= start <= prev.end + gap + 1e-6:
            prev.end = max(prev.end, end)
            return
        unit = unit or rule.unit
        number = f"{value:.3f}".rstrip("0").rstrip(".")
        if unit in ("notes", "files", "matches"):
            amount = plural(int(value), {"notes": "note", "files": "file", "matches": "match"}[unit])
        elif key == "draft":
            amount = f"quality {value:.0f} of 5"
        elif " " in unit:
            measure, symbol = unit.rsplit(" ", 1)
            amount = f"{measure} {number} {symbol}"
        else:
            amount = f"{number} {unit}"
        advice = rule.advice
        if key == "end" and detail:
            advice = "Extend the time line through the last step."
        words = f"{rule.title} · {detail + ' · ' if detail else ''}{amount}. {advice}"
        row = Remark(key, start, end, subject, words, step)
        self.rows.append(row)
        self._last[identity] = row

    def timing(self, spans, length):
        last = 0.
        for start, end in sorted(spans):
            if start > last:
                self.test("pause", last, start - last, end=start)
            last = max(last, end)
        if last < length:
            self.test("pause", last, length - last, end=length)
        if last:
            detail = "The time line ends before the last step" if length < last - 1e-5 else ""
            self.test("end", min(length, last), max(0, length - last), detail, end=length)

    def label(self, start, end, text, step=None):
        if text.strip():
            self.test("short", start, len(text.strip()) / max(.001, end - start), text[:48],
                      end=end, subject=text, step=step)

    def top(self, existing, fps=None):
        """Use the note's *resolved* stretch after a Build. The caller restricts existing to this film."""
        order = {k: i for i, k in enumerate(RULES)}
        # Notes store whole frames. A step target can fall halfway between two.
        tolerance = .5 / fps + 1e-6 if fps else 1e-5
        result = []
        for r in sorted(self.rows, key=lambda x: (order[x.rule], x.start)):
            if any(n["source"] == "app:" + r.rule and n.get("subject", "") == r.subject
                   and n["start"] <= r.end + tolerance and n["end"] >= r.start - tolerance
                   for n in existing):
                continue
            result.append(r)
            if len(result) == 12:
                break
        return result
