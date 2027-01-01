"""The passenger cell and four instances of a road wheel. See tasks/1042/g/REF.md."""

from dataclasses import dataclass

from . import cars, parts, kit, modular, spec, car_detail, car_running

BUDGET = {"cab": (143000, 44200, 9950), "wheel": (10000, 2500, 500), "inside": (16500, 5800, 0)}
FAR = {"cab": 140, "wheel": 22}


@dataclass(frozen=True)
class Dimensions:
    size: spec.Size
    wheelbase: float
    tracks: tuple
    radius: float
    section: float
    arch: float
    pickup: bool = False


class Layout:
    clashes = ()

    def __init__(self, sp):
        self.sp = sp
        self.d = spec.design_of(sp).frame.dimensions

    def value(self, name):
        return self.sp.get(name) or 0

    def size(self):
        return self.d.size

    def coupling(self):
        return {}

    def axle_list(self):
        d = self.d
        return [
            kit.Axle(
                x,
                track / 2,
                d.radius,
                d.section,
                {"L": "wheel_" + k + "l", "R": "wheel_" + k + "r"},
                steered=k == "f",
                driven=(k == "r") == d.pickup,
            )
            for k, x, track in zip("fr", (0.0, -d.wheelbase), d.tracks)
        ]

    def full_pieces(self):
        frame = spec.design_of(self.sp).frame
        values = modular.Values(
            frame.gear,
            {
                "pickup": self.d.pickup,
                "hand": 1 if self.sp["driving_side"] == "left" else -1,
                "wheelbase": self.d.wheelbase,
            },
        )
        return self.pieces() + [modular.Piece(frame.gear, values, (0.0, 0.0, 0.0), kind="rails")]

    def pieces(self):
        frame = spec.design_of(self.sp).frame
        main = modular.Values(
            frame.shell, {"hand": 1 if self.sp["driving_side"] == "left" else -1, "pose": cars.pose(self.sp)}
        )
        out = [modular.Piece(frame.shell, main, (0.0, 0.0, 0.0), kind="cab")]
        inside = modular.Values(frame.trim, {"pickup": self.d.pickup, "hand": main.hand})
        out.append(modular.Piece(frame.trim, inside, (0.0, 0.0, 0.0), kind="inside"))
        wheel = modular.Values(frame.wheel, {"tyre_r": self.d.radius, "tyre_w": self.d.section})
        for a in self.axle_list():
            for side, s in (("L", 1), ("R", -1)):
                out.append(modular.Piece(frame.wheel, wheel, (a.x, s * a.y, a.r), (1, s), a.wheels[side], "wheel"))
        return out


def cabin_at(v):
    return car_detail.cabin(v) if v.near else kit.Model([])


class CarFrame(modular.Frame):
    full = True
    limits = BUDGET, FAR
    most = (60000, 12000)

    def __init__(self, key, label, dimensions, body):
        super().__init__()
        from .car_skin import road_wheel

        self.dimensions = dimensions

        def shell(v):
            m = body(v)
            if not v.split and v.pose:
                m.parts = parts.opened(m.parts, m.doors, v.pose)
            return m

        self.shell = modular.Module(key, label, shell, full=True, moving=cars.OPENINGS)
        self.gear = modular.Module(key + "_chassis", "Running gear", car_running.running, full=True)
        self.trim = modular.Module(key + "_cabin", "Passenger cell", cabin_at, full=True)
        self.wheel = modular.Module("passenger_alloy", "Alloy wheel", road_wheel, full=True)

    def fields(self, sp):
        return cars.FIELDS

    def work_out(self, sp):
        return Layout(sp)

    def drawn(self, sp, split=False):
        if split and cars.pose(sp):
            sp = dict(sp, **dict.fromkeys(cars.OPENINGS, 0))
        return self.layout(sp)

    def title(self, sp):
        return self.shell.label

    def make(self, sp, level="near", split=False):
        lay = self.drawn(sp, split)
        return modular.joined(modular.pieces_at(lay, level), lay.axle_list(), level, split, BUDGET)


def design(key, label, dimensions, body, colour):
    frame = CarFrame(key, label, dimensions, body)
    return spec.Design(
        key,
        label,
        "pickup" if dimensions.pickup else "car",
        lambda sp: dimensions.size,
        frame.make,
        frame=frame,
        fields=(),
        colour=colour,
    )
