# Study 0911, round 2: a road vehicle of the app on its springs, with a trailer or without; what opens on it opens. <name>.json gives axles, tyres,
# hinges and - guessed for this trial, no vehicle of the app has them yet - tonnes, height of the middle of weight and how often it bobs a second.
# The wheels stand on the ground (hills, humps); the body above them swings up and down, nods and leans on a spring and a damper at every wheel.
class_name Ride
extends Node3D

const G := 9.81
var game                               # main.gd: high(x, y), hits
var cars := []                         # [Car] the truck and what it pulls
var x := 0.0; var y := 0.0; var a := 0.0
var v := 0.0; var s := 0.0
var spin := 0.0
var words := ""
var bend := 0.0                        # one over the radius she turns on
const DROOP := .10                     # how far a wheel hangs down, m
var L := 3.5                           # first to (middle of) the rear axles
var tight := .7
var fast := 24.0
var coupled := true

class Car:
	var d := {}
	var root: Node3D
	var n := {}
	var rest := {}
	var a := 0.0                       # heading
	var at := Vector2.ZERO             # its zero on the map
	var z := 0.0; var vz := 0.0        # body over its rest height, at the middle of its axles
	var p := 0.0; var vp := 0.0        # nose up + (slope)
	var r := 0.0; var vr := 0.0        # left side up + (slope)
	var fresh := true
	var holds := 1.0                   # share of its wheels on the road
	var steers := 1.0
	var bend := 0.0
	var wheels := []                   # {x, y, r, node, steered, h and v (its own height and speed), g (road under it), on, w (how far it is pushed up into the body)}
	var mid := 0.0
	var long := 5.0
	var open := {}                     # node -> [is, wanted]
	var base := Vector3.ZERO           # last ground under it

func add(name_: String) -> void:
	take(game.js(name_ + ".json"), game.glb(name_ + "_near.glb"))

func clear() -> void:                                                # all its vehicles away, to take others
	for c in cars:
		c.root.queue_free()
	cars.clear()

func take(d: Dictionary, root: Node3D) -> void:
	var c := Car.new()
	c.d = d
	c.root = root
	add_child(c.root)
	var todo := [c.root]
	while todo:
		var q: Node = todo.pop_back()
		c.n[String(q.name)] = q
		if q is Node3D:
			c.rest[String(q.name)] = q.transform
		todo.append_array(q.get_children())
	for ax in c.d.axles:
		for sd in ["L", "R"]:
			c.wheels.append({"x": float(ax.x), "y": ax.y * (1 if sd == "L" else -1), "r": ax.r, "node": key(ax.wheels[sd]), "steered": ax.steered, "w": 0.0, "h": 0.0, "v": 0.0, "g": 0.0, "g0": 0.0, "on": true})
	for w in c.wheels:
		c.mid += w.x / c.wheels.size()
	c.long = c.d.size.front - c.d.size.rear
	for m in c.d.moves:
		if c.n.has(key(m)):
			c.open[m] = [0.0, 0.0]
	if cars.is_empty():
		var xs := []
		for ax in c.d.axles:
			if not ax.steered:
				xs.append(ax.x)
		L = -(xs.reduce(func(p_, q_): return p_ + q_, 0.0) / xs.size())
	cars.append(c)

static func key(nm: String) -> String:
	return nm.replace(".", "_").replace(":", "_")

func put(px: float, py: float, pa: float) -> void:
	x = px; y = py; a = pa
	v = 0.0; s = 0.0
	bend = 0.0
	coupled = true
	for c in cars:
		c.a = pa
		c.fresh = true
	seat(0.0, 0.0, 0.0)

func pin() -> float:                                                 # king pin to the middle of the trailer's axles
	return cars[1].d.hitch[1][0] - cars[1].mid

func hook() -> Vector2:
	var h: float = cars[0].d.couplings.fifth_wheel[0]
	return Vector2(x + cos(a) * h, y + sin(a) * h)

func follow() -> void:
	if cars.size() > 1 and coupled:
		var c: Car = cars[1]
		var h := hook()
		c.at = h - Vector2(cos(c.a), sin(c.a)) * c.d.hitch[1][0]

func go(gas: float, turn: float, dt: float) -> void:
	var acc := 1.6 if cars.size() > 1 else 2.6
	if gas * v < 0:
		acc = 5.0
	var was_v := v
	v = move_toward(v, gas * (fast if gas > 0 else 4.0), (acc if gas else 1.2) * dt * cars[0].holds)       # wheels in the air neither push nor brake
	var most := deg_to_rad(lerpf(42.0, 4.0, clampf(absf(v) / fast, 0, 1)))
	if cars.size() > 1 and coupled and v > 0:                          # a driver eases the wheel before the trailer folds against the cab
		var fold := angle_difference(cars[1].a, a)
		if fold * turn > 0:
			most *= clampf((deg_to_rad(80) - absf(fold)) / deg_to_rad(30), 0, 1)
	s = move_toward(s, turn * most, tight * dt)
	if cars[0].steers > .2:                                            # front wheels in the air: she goes on turning as she did
		bend = tan(s) / L
	var ds := v * dt
	var was := [x, y, a, cars[1].a if cars.size() > 1 else 0.0]
	if ds:
		var h0 := hook() if cars.size() > 1 else Vector2.ZERO
		var rx := x - cos(a) * L + cos(a) * ds
		var ry := y - sin(a) * L + sin(a) * ds
		a += ds * bend
		x = rx + cos(a) * L
		y = ry + sin(a) * L
		if cars.size() > 1 and coupled:
			var c: Car = cars[1]
			var m := hook() - h0
			var da := (-sin(c.a) * m.x + cos(c.a) * m.y) / pin()
			c.a += da
			c.bend = lerpf(c.bend, da / ds if absf(ds) > .001 else c.bend, minf(1, dt * 8))
		follow()
		if (cars.size() > 1 and coupled and absf(angle_difference(cars[1].a, a)) > deg_to_rad(86)) or game.bumps_into(self):
			x = was[0]; y = was[1]; a = was[2]
			if cars.size() > 1:
				cars[1].a = was[3]
			follow()
			v = 0.0
			ds = 0.0
	spin += ds
	seat(dt, (v - was_v) / dt if ds else 0.0, v * v * bend)

func seat(dt: float, push: float, side: float) -> void:
	cars[0].a = a
	cars[0].at = Vector2(x, y)
	follow()
	for i in cars.size():
		if i == 1 and not coupled:                                       # it stands where it was left
			continue
		var c: Car = cars[i]
		var f := Vector2(cos(c.a), sin(c.a))
		var l := Vector2(-f.y, f.x)
		for w in c.wheels:
			var q: Vector2 = c.at + f * w.x + l * w.y
			w["g0"] = w.get("g", 0.0)
			w["g"] = under(q, f, w.r)
	if cars[0].fresh or dt <= 0:
		for i in cars.size():
			if i == 0 or coupled:
				stand(i)
	else:
		var n := maxi(1, ceili(dt * 500.0))
		for k in n:
			for i in cars.size():
				if i == 0 or coupled:
					spring(i, dt / n, (k + 1.0) / n, dt, push, side)
	for i in cars.size():
		show_car(cars[i])

const ROUND := [[0.0, 0.0], [.35, .0633], [-.35, .0633], [.7, .2859], [-.7, .2859]]

func under(q: Vector2, f: Vector2, r: float) -> float:              # how high the road pushes a round tyre: it bridges a narrow dip and climbs a kerb with its rim
	var h := -1e9
	for p in ROUND:
		h = maxf(h, game.road(q.x + f.x * r * p[0], q.y + f.y * r * p[0]) - r * p[1])
	return h

func nose(c: Car) -> float:                                          # height of the king pin's place over its rest height
	var t: Car = cars[0]
	return t.z + (t.d.couplings.fifth_wheel[0] - t.mid) * t.p + t.d.couplings.fifth_wheel[2] - c.d.hitch[1][2]

func stand(i: int) -> void:                                          # stands still: the plane through the ground under the wheels
	var c: Car = cars[i]
	var g := []
	for w in c.wheels:
		g.append(w.g)
	fit(c, g)
	if i == 1:
		c.p = (nose(c) - c.z) / (c.d.hitch[1][0] - c.mid)
	c.vz = 0; c.vp = 0; c.vr = 0
	c.bend = 0.0
	c.fresh = false
	for w in c.wheels:
		w.h = w.g
		w.v = 0.0
		w.on = true
	for q in 400:                                                    # and settles on her springs
		spring(i, .004, 1.0, 1.0, 0.0, 0.0, 4.0)
	c.vz = 0; c.vp = 0; c.vr = 0

# Everything per tonne of body. A wheel is a weight of its own between two springs: the soft one up to the body, the stiff tyre down to the road, which can only
# push. So over a crest or into a dip, taken fast enough, it leaves the road and falls no faster than anything falls.
const WHEEL := .15                     # the wheels' weight against the body's
const TYRE := 8.0                      # the tyre's stiffness against the spring's

func spring(i: int, h: float, part: float, dt: float, push: float, side: float, still := 1.0) -> void:
	var c: Car = cars[i]
	var semi := i == 1
	var n := c.wheels.size()
	var w0: float = TAU * c.d.bob
	var k := w0 * w0 / n
	var c0 := 2 * .32 * w0 / n * still
	var mu := WHEEL / n
	var fz := -G; var mp := 0.0; var mr := 0.0
	var on := 0.0; var front := 0.0; var fronts := 0.0
	for j in n:
		var w: Dictionary = c.wheels[j]
		var off: float = w.x - c.mid
		var body: float = c.z + off * c.p + w.y * c.r
		var u: float = w.h - body                                       # pushed up into the body +
		var vel: float = w.v - (c.vz + off * c.vp + w.y * c.vr)
		var dd := c0 if vel > 0 else c0 * 1.7                            # (dampers hold back more going out than going in)
		var F: float = maxf(0.0, G / n + k * u + dd * vel)                    # the spring holds the body up; hanging free it does not pull
		if u > .09:                                                      # rubber stop above
			F += 9.0 * k * (u - .09) * (1.0 if vel > 0 else .4)            # (and gives back less than it took)
		elif u < -DROOP:                                                 # strap below
			F += 9.0 * k * (u + DROOP) * (1.0 if vel < 0 else .4)
		var o: Dictionary = c.wheels[j ^ 1]                              # the bar between left and right, and what keeps it from rocking
		var uo: float = o.h - (c.z + (o.x - c.mid) * c.p + o.y * c.r)
		F += .45 * k * (u - uo) + .9 * c0 * (vel - (o.v - (c.vz + (o.x - c.mid) * c.vp + o.y * c.vr)))
		var g: float = lerpf(w.g0, w.g, part)
		var gv: float = clampf((w.g - w.g0) / dt, -8, 8)
		var T: float = G * (1 + WHEEL) / n + TYRE * k * (g - w.h)
		T = maxf(0.0, T + .15 * c0 * (gv - w.v)) if T > 0 else 0.0        # (a tyre pushes, it never pulls)
		w.on = T > 0
		if w.on:
			on += 1
		if w.steered:
			fronts += 1
			front += 1 if w.on else 0
		w.v += ((T - F) / mu - G) * h
		w.h += w.v * h
		fz += F
		mp += F * off
		mr += F * w.y
	c.holds = on / n
	c.steers = front / fronts if fronts else 1.0
	var ry := pow(c.long * .27, 2)
	var rr := pow(c.d.size.width * .42, 2)
	mr += side * c.d.high * .55 * c.holds                              # it leans out of the bend
	if semi:
		var t: Car = cars[0]
		mr += pow(w0, 2) * rr * 1.2 * (t.r - c.r) + 1.5 * w0 * rr * (t.vr - c.vr)
	c.vz += fz * h
	c.vr = clampf(c.vr + mr / rr * h, -3, 3)
	c.z += c.vz * h
	c.r += c.vr * h
	if not semi:
		c.vp = clampf(c.vp + (mp + push * c.d.high * .55 * c.holds) / ry * h, -3, 3)
		c.p += c.vp * h
	else:
		var was: float = c.p
		c.p = (nose(c) - c.z) / (c.d.hitch[1][0] - c.mid)
		c.vp = (c.p - was) / h

func plane_r(c: Car, g: Array) -> float:
	var up := 0.0
	var q := 0.0
	for j in g.size():
		up += g[j] * c.wheels[j].y
		q += c.wheels[j].y * c.wheels[j].y
	return up / q

func fit(c: Car, g: Array) -> void:
	c.z = 0.0
	var q := 0.0
	var sp := 0.0
	for j in g.size():
		c.z += g[j] / g.size()
	for j in g.size():
		var o: float = c.wheels[j].x - c.mid
		sp += (g[j] - c.z) * o
		q += o * o
	c.p = sp / maxf(q, .01)
	c.r = plane_r(c, g)

func show_car(c: Car) -> void:
	var f := Vector2(cos(c.a), sin(c.a))
	var X := Vector3(f.x, c.p, -f.y).normalized()
	var P := Vector3(-f.y, c.r, -f.x)
	P = (P - X * X.dot(P)).normalized()
	c.root.global_transform = Transform3D(Basis(X, X.cross(P), -P), Vector3(c.at.x, c.z - c.mid * c.p, -c.at.y))
	if c != cars[0] and coupled:                                      # its king pin sits in the fifth wheel, also when the truck nods
		c.root.global_position += cars[0].root.global_transform * v3(cars[0].d.couplings.fifth_wheel) - c.root.global_transform * v3(c.d.hitch[1])
	for w in c.wheels:
		w.w = maxf(w.h, w.g - .03) - (c.z + (w.x - c.mid) * c.p + w.y * c.r)      # (drawn: a tyre is pressed in by 3 cm at most)
		var q: Node3D = c.n[w.node]
		var t: Transform3D = c.rest[w.node]
		q.transform = Transform3D(Basis(Vector3.UP, turned(c, w) if w.steered else 0.0) * Basis(Vector3.BACK, -spin / w.r) * t.basis, t.origin + Vector3(0, w.w, 0))
	for j in c.d.axles.size():                                        # axle, dampers and what steers go with the wheels
		var l: Dictionary = c.wheels[j * 2]
		var r: Dictionary = c.wheels[j * 2 + 1]
		var up: float = (l.w + r.w) / 2
		var tilt := atan2(l.w - r.w, 2 * l.y)
		for nm in ["beam", "track_rod", "damper_low.L", "damper_low.R", "knuckle.L", "knuckle.R"]:
			var k := key("axle%d.%s" % [j + 1, nm])
			if c.n.has(k):
				var t: Transform3D = c.rest[k]
				var B := Basis(Vector3.RIGHT, tilt)
				var o := Vector3(t.origin.x, t.origin.y + up + tilt * -t.origin.z, t.origin.z)
				c.n[k].transform = Transform3D((B * Basis(Vector3.UP, turned(c, l)) if "knuckle" in nm and l.steered else B) * t.basis, o)
	if c.n.has("steer") and c.d.steer:
		var ax := v3(c.d.steer[1]).normalized()
		c.n["steer"].transform = Transform3D(Basis(ax, -s * 9.0 if ax.x < 0 else s * 9.0) * c.rest["steer"].basis, c.rest["steer"].origin)

func turned(c: Car, w: Dictionary) -> float:                         # a trailer's steered axle runs after the bend, it does not turn with the truck's wheel
	if c == cars[0]:
		return s if w.x > -L * .5 else -atan((-L - w.x) * bend) * 1.0
	var fixed := 0.0
	var n := 0
	for q in c.wheels:
		if not q.steered:
			fixed += q.x
			n += 1
	return clampf(atan((w.x - fixed / maxi(n, 1)) * c.bend), -.35, .35)

static func v3(q) -> Vector3:
	return Vector3(q[0], q[2], -q[1])

# --- what opens ---

func list() -> Array:                                                # [[car, node, words]] in the order of the number keys
	var out := []
	for c in cars:
		for m in c.open:
			out.append([c, m, c.d.moves[m].words + ("" if c == cars[0] else " (trailer)")])
	return out

func toggle(i: int) -> void:
	var q := list()
	if i < q.size():
		var o: Array = q[i][0].open[q[i][1]]
		o[1] = 0.0 if o[1] > .5 else 1.0

func moves(dt: float) -> void:
	for c in cars:
		for m in c.open:
			var o: Array = c.open[m]
			if o[0] == o[1] and c.has_meta(m):
				continue
			c.set_meta(m, true)
			o[0] = move_toward(o[0], o[1], dt * (.12 if m in ["tip", "legs", "ramps"] else .55))
			var e: Dictionary = c.d.moves[m]
			var t: Transform3D = c.rest[key(m)]
			var ax := v3(e.axis).normalized()
			var part: float = e.far * smoothstep(0, 1, o[0])
			if m == "legs":                                                # legs of a road trailer are drawn down; on the road they are up
				part = e.far * (1.0 - smoothstep(0, 1, o[0]))
			c.n[key(m)].transform = Transform3D(t.basis, t.origin + ax * part) if e.how == "slide" else Transform3D(Basis(ax, deg_to_rad(part)) * t.basis, t.origin)

func couple() -> String:                                             # leave the trailer standing on its legs, or take it along again
	if cars.size() < 2:
		return ""
	var c: Car = cars[1]
	if coupled:
		if c.open.has("legs") and c.open.legs[0] < 1:
			c.open.legs[1] = 1.0
			return "legs go down first: press C again when they stand"
		coupled = false
		return "uncoupled: the trailer stands on its legs"
	var f := Vector2(cos(c.a), sin(c.a))
	var king: Vector2 = c.at + f * c.d.hitch[1][0]
	if king.distance_to(hook()) < .6 and absf(angle_difference(c.a, a)) < deg_to_rad(60):
		coupled = true
		if c.open.has("legs"):
			c.open.legs[1] = 0.0
		return "coupled"
	return "the king pin is %.1f m from the fifth wheel: back under it" % king.distance_to(hook())
