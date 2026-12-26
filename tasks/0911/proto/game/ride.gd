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
	var wheels := []                   # {x, y, r, node, steered, w (how far it is pushed up now)}
	var mid := 0.0
	var long := 5.0
	var open := {}                     # node -> [is, wanted]
	var base := Vector3.ZERO           # last ground under it

func add(name_: String) -> void:
	var c := Car.new()
	c.d = game.js(name_ + ".json")
	c.root = game.glb(name_ + "_near.glb")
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
			c.wheels.append({"x": float(ax.x), "y": ax.y * (1 if sd == "L" else -1), "r": ax.r, "node": key(ax.wheels[sd]), "steered": ax.steered, "w": 0.0})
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
	v = move_toward(v, gas * (fast if gas > 0 else 4.0), (acc if gas else 1.2) * dt)
	var most := deg_to_rad(lerpf(42.0, 4.0, clampf(absf(v) / fast, 0, 1)))
	if cars.size() > 1 and coupled and v > 0:                          # a driver eases the wheel before the trailer folds against the cab
		var fold := angle_difference(cars[1].a, a)
		if fold * turn > 0:
			most *= clampf((deg_to_rad(80) - absf(fold)) / deg_to_rad(30), 0, 1)
	s = move_toward(s, turn * most, tight * dt)
	var ds := v * dt
	var was := [x, y, a, cars[1].a if cars.size() > 1 else 0.0]
	if ds:
		var h0 := hook() if cars.size() > 1 else Vector2.ZERO
		var rx := x - cos(a) * L + cos(a) * ds
		var ry := y - sin(a) * L + sin(a) * ds
		a += ds * tan(s) / L
		x = rx + cos(a) * L
		y = ry + sin(a) * L
		if cars.size() > 1 and coupled:
			var c: Car = cars[1]
			var m := hook() - h0
			c.a += (-sin(c.a) * m.x + cos(c.a) * m.y) / pin()
		follow()
		if (cars.size() > 1 and coupled and absf(angle_difference(cars[1].a, a)) > deg_to_rad(86)) or game.bumps_into(self):
			x = was[0]; y = was[1]; a = was[2]
			if cars.size() > 1:
				cars[1].a = was[3]
			follow()
			v = 0.0
			ds = 0.0
	spin += ds
	seat(dt, (v - was_v) / dt if ds else 0.0, v * v * tan(s) / L)

func seat(dt: float, push: float, side: float) -> void:
	cars[0].a = a
	cars[0].at = Vector2(x, y)
	follow()
	for i in cars.size():
		if i == 1 and not coupled:                                       # it stands where it was left
			continue
		spring(i, dt, push, side)
		show_car(cars[i])

func spring(i: int, dt: float, push: float, side: float) -> void:
	var c: Car = cars[i]
	var f := Vector2(cos(c.a), sin(c.a))
	var l := Vector2(-f.y, f.x)
	var g := []
	for w in c.wheels:
		var q: Vector2 = c.at + f * w.x + l * w.y
		g.append(game.road(q.x, q.y))
	var semi := i == 1 and coupled
	var tied: Car = cars[0] if semi else null
	var nose := 0.0                                                   # height of the king pin's place over its rest height
	if semi:
		var h: float = tied.d.couplings.fifth_wheel[0]
		nose = tied.z + (h - tied.mid) * tied.p + tied.d.couplings.fifth_wheel[2] - c.d.hitch[1][2]
	elif i == 1:
		nose = c.get_meta("nose", 0.0)
	if c.fresh or dt <= 0:                                            # stands still: the plane through the ground under the wheels
		fit(c, g)
		if i == 1:
			c.p = (nose - c.z) / (c.d.hitch[1][0] - c.mid)
		c.vz = 0; c.vp = 0; c.vr = 0
		c.fresh = false
	else:
		var w0: float = TAU * c.d.bob
		var m := c.wheels.size()
		var kk := w0 * w0 / m                                             # a spring's strength and its damper, for a tonne of the body
		var dd := 2 * .32 * w0 / m
		var fz := 0.0; var mp := 0.0; var mr := 0.0
		for j in m:
			var w: Dictionary = c.wheels[j]
			var off: float = w.x - c.mid
			var body: float = c.z + off * c.p + w.y * c.r
			var up: float = g[j] - body
			var vel: float = (g[j] - w.get("g", g[j])) / dt - (c.vz + off * c.vp + w.y * c.vr)
			w["g"] = g[j]
			var F := kk * up + dd * clampf(vel, -4, 4)
			if absf(up) > .10:                                              # the rubber stop
				F += 9.0 * kk * (up - signf(up) * .10) + 3.0 * dd * clampf(vel, -4, 4)
			fz += F
			mp += F * off
			mr += F * w.y
		var ry := pow(c.long * .27, 2)
		var rr := pow(c.d.size.width * .42, 2)
		mr -= pow(w0, 2) * rr * .9 * (c.r - plane_r(c, g))                  # the bar that keeps it from leaning
		mr += side * c.d.high * .55                                        # it leans out of the bend
		if semi:
			mr += pow(w0, 2) * rr * 1.2 * (tied.r - c.r) + 1.5 * w0 * rr * (tied.vr - c.vr)
		c.vz += fz * dt
		c.vr = clampf(c.vr + mr / rr * dt, -3, 3)
		c.z += c.vz * dt
		c.r += c.vr * dt
		if i == 0:
			c.vp += (mp + push * c.d.high * .55) / ry * dt
			c.p += c.vp * dt
		else:
			c.p = (nose - c.z) / (c.d.hitch[1][0] - c.mid)
	for j in c.wheels.size():
		var w: Dictionary = c.wheels[j]
		w.w = g[j] - (c.z + (w.x - c.mid) * c.p + w.y * c.r)
		w["g"] = g[j]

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
		var q: Node3D = c.n[w.node]
		var t: Transform3D = c.rest[w.node]
		q.transform = Transform3D(Basis(Vector3.UP, s if w.steered else 0.0) * Basis(Vector3.BACK, -spin / w.r) * t.basis, t.origin + Vector3(0, w.w, 0))
	for j in c.d.axles.size():                                        # axle, dampers and what steers go with the wheels
		var l: Dictionary = c.wheels[j * 2]
		var r: Dictionary = c.wheels[j * 2 + 1]
		var up: float = (l.w + r.w) / 2
		var tilt := atan2(l.w - r.w, 2 * l.y)
		for nm in ["beam", "track_rod", "damper_low.L", "damper_low.R", "knuckle.L", "knuckle.R"]:
			var k := key("axle%d.%s" % [j + 1, nm])
			if c.n.has(k):
				var t: Transform3D = c.rest[k]
				var B := Basis(Vector3.RIGHT, -tilt)
				var o := Vector3(t.origin.x, t.origin.y + up + tilt * -t.origin.z, t.origin.z)
				c.n[k].transform = Transform3D((B * Basis(Vector3.UP, s) if "knuckle" in nm else B) * t.basis, o)
	if c.n.has("steer") and c.d.steer:
		var ax := v3(c.d.steer[1]).normalized()
		c.n["steer"].transform = Transform3D(Basis(ax, -s * 9.0 if ax.x < 0 else s * 9.0) * c.rest["steer"].basis, c.rest["steer"].origin)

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
		c.set_meta("nose", c.z + pin() * c.p)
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
