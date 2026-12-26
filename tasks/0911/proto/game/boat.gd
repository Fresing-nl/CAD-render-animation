# Study 0911, round 2: a boat of the app that floats, sails and works her deck crane. Weight, GM, roll period, damping, speeds and turning circle are the
# app's own numbers for her (<name>.json); how the waves move her: the hull averages every wave over her length and breadth (as core/vessel_motion.py does),
# then heave, pitch and roll swing towards that on their own periods.     Fresing (x, y, z) = Godot (x, z, -y); her own zero: middle of her length, water.
class_name Boat
extends Node3D

var d := {}
var sea: Sea
var n := {}
var rest := {}
var x := 0.0; var y := 0.0; var a := 0.0
var v := 0.0; var turn := 0.0            # m/s ahead, radians a second
var gas := 0.0; var helm := 0.0
var z := 0.0; var vz := 0.0
var pitch := 0.0; var vp := 0.0          # bow up +
var roll := 0.0; var vr := 0.0           # port side up +
var T_heave := 3.0; var T_pitch := 3.0; var T_roll := 5.0
var L := 10.0; var B := 4.0
var spin := 0.0
var hold := .3                            # how much the water holds her rolling back: the app's own number is less, for a ship that lies still; here she soon goes with the wave
var last := []                            # what the waves wanted a moment ago
var crane := {}                          # {boom, jib, out, slew, rope} and what hangs in it
var hook_at := Vector3.ZERO; var hook_v := Vector3.ZERO
var load_: Node3D = null
var rope_bar: MeshInstance3D
var open := {}                           # node -> [is, wanted]
const G := 9.81

static func v3(p) -> Vector3:
	return Vector3(p[0], p[2], -p[1])

func setup(root: Node3D, info: Dictionary, s: Sea) -> void:
	d = info
	sea = s
	add_child(root)
	var todo := [root]
	while todo:
		var q: Node = todo.pop_back()
		n[String(q.name)] = q
		if q is Node3D:
			rest[String(q.name)] = q.transform
		todo.append_array(q.get_children())
	L = d.kind.lwl
	B = d.kind.bwl
	var wide: float = 2.0 * d.kind.demi if d.kind.demi > 0 else d.kind.bwl
	var area: float = L * wide * .85
	var V: float = d.kind.weight / 1.025
	T_heave = TAU / sqrt(G * area / (2.0 * V))                       # (as much water goes along as she weighs)
	T_pitch = TAU / sqrt(G * (L * L / 12.0 * area / V * .8) / (2.0 * pow(.25 * L, 2)))
	T_roll = d.figures.roll_period
	hold = maxf(d.kind.roll_damping, float(sea.game.opt.get("hold", ".5" if L < 40 else ".45")))
	for m in d.moves:
		if "door" in m or m == "mob":
			open[m] = [0.0, 0.0]
	if d.cranes.size():
		var c: Dictionary = d.cranes[0]
		crane = {"boom": c.pose[0], "jib": c.pose[1], "out": c.pose[2], "slew": c.pose[3], "rope": .30 * c.k}
		rope_bar = MeshInstance3D.new()
		var b := CylinderMesh.new()
		b.top_radius = .012 * maxf(1, c.k)
		b.bottom_radius = b.top_radius
		b.height = 1
		b.radial_segments = 6
		var k := StandardMaterial3D.new()
		k.albedo_color = Color(.03, .03, .03)
		b.material = k
		rope_bar.mesh = b
		rope_bar.top_level = true
		add_child(rope_bar)
		pose_crane()
		hook_at = tip() - Vector3(0, crane.rope, 0)

# --- how she lies in the water ---

func wanted() -> Array:                                              # what the waves want of her now: [height, slope to the bow, slope to port]
	var p := sea.rest(x, y)
	var ca := cos(a)
	var sa := sin(a)
	var h := 0.0
	var sx := 0.0
	var sy := 0.0
	for r in sea.rows:
		var f: float = r[3] * (r[1] * p.x + r[2] * p.y) + r[4] - r[5] * sea.t
		var kx: float = r[3] * (r[1] * ca + r[2] * sa) * L / 2
		var ky: float = r[3] * (r[2] * ca - r[1] * sa) * B / 2
		var ax := sinc(kx)
		var ay := sinc(ky)
		h += r[0] * ax * ay * sin(f)
		var c: float = r[0] * cos(f)
		sx += c * kx / (L / 2) * fit(kx) * ay
		sy += c * ky / (B / 2) * fit(ky) * ax
	return [h, sx, sy]

static func sinc(u: float) -> float:
	return 1.0 - u * u / 6.0 if absf(u) < .001 else sin(u) / u

static func fit(u: float) -> float:
	return 1.0 - u * u / 10.0 if absf(u) < .02 else 3.0 * (sin(u) - u * cos(u)) / (u * u * u)

func swing(is_: float, vel: float, to: float, to_v: float, T: float, damp: float, dt: float) -> Vector2:
	var w := TAU / T                                                 # the water damps her against its own movement: she goes along with a slow wave
	vel += (w * w * (to - is_) + 2.0 * damp * w * (to_v - vel)) * dt
	return Vector2(is_ + vel * dt, vel)

func go(dt: float) -> void:
	var top: float = d.kind.top * .5144
	var tau: float = maxf(d.kind.accel_s, 4) / 2.3
	var to := gas * (top if gas > 0 else top * .35)
	v += (to - v) / (tau if absf(to) > absf(v) else tau * .7) * dt
	var R: float = d.kind.turn_lengths * d.kind.length / 2.0         # full helm: her own turning circle; standing still: on her thrusters or two screws
	var rate := v / R * helm
	if absf(v) < 1.5:
		rate += helm * deg_to_rad(d.kind.spin / 60.0) * .6 * (1.0 - absf(v) / 1.5)
	turn += (rate - turn) * dt / maxf(1.0, d.kind.length / 25.0)
	a += turn * dt
	x += cos(a) * v * dt
	y += sin(a) * v * dt
	var w := wanted()
	var wv := [0.0, 0.0, 0.0]
	if last.size() and dt > 0:
		for i in 3:
			wv[i] = clampf((w[i] - last[i]) / dt, -6, 6)
	last = w
	var q := swing(z, vz, w[0], wv[0], T_heave, .45, dt)
	z = q.x; vz = q.y
	var trim := 0.0
	var fr := absf(v) / sqrt(G * L)
	if fr > .35:
		trim = deg_to_rad(3.2) * smoothstep(.35, .9, fr)
	q = swing(pitch, vp, w[1] + trim, wv[1], T_pitch, .45, dt)
	pitch = q.x; vp = q.y
	var lean := v * turn / G * .8                                    # she leans out of a turn to port: port side up
	if crane:
		lean += heel()
	q = swing(roll, vr, w[2] + lean, wv[2], T_roll, hold, dt)
	roll = q.x; vr = q.y
	place()
	spin += (gas * 14.0 + v) * dt
	for m in d.moves:
		if d.moves[m].free and n.has(m):
			var ax := v3(d.moves[m].axis)
			var t: Transform3D = rest[m]
			n[m].transform = Transform3D(Basis(ax.normalized(), sea.t * 2.2 if "radar" in m else spin) * t.basis, t.origin)
		elif "rudder" in m and n.has(m):
			n[m].transform = Transform3D(Basis(Vector3.UP, -helm * .6) * rest[m].basis, rest[m].origin)
		elif open.has(m) and n.has(m):
			var o: Array = open[m]
			o[0] = move_toward(o[0], o[1], dt * .8)
			var far: float = d.moves[m].hi if absf(d.moves[m].hi) > absf(d.moves[m].lo) else d.moves[m].lo
			var ax := v3(d.moves[m].axis).normalized()
			n[m].transform = Transform3D(Basis(ax, deg_to_rad(far * o[0])) * rest[m].basis, rest[m].origin) if d.moves[m].how == "turn" else Transform3D(rest[m].basis, rest[m].origin + ax * far * o[0])
	if crane:
		pose_crane()
		hang(dt)

func place() -> void:
	var X := Vector3(cos(a) * cos(pitch), sin(pitch), -sin(a) * cos(pitch))
	var P := Vector3(-sin(a), 0, -cos(a))                            # to port
	P = (P - X * X.dot(P)).normalized()
	var U := P.cross(X).normalized() * -1.0
	U = X.cross(-P).normalized()
	if U.y < 0:
		U = -U
	global_transform = Transform3D(Basis(X, U, -P) * Basis(Vector3.RIGHT, roll), Vector3(x, z, -y))

# --- her deck crane: a boom and a jib with their two rams, two telescopes, a winch ---

func pts(boom: float, jib: float) -> Dictionary:                     # the pins seen from the side (forward, up), as core/boats/boat_kit.Crane.points
	var c: Dictionary = d.cranes[0]
	var A := Vector2(c.A[0], c.A[1])
	var u := deg_to_rad(boom)
	var w := deg_to_rad(jib)
	var el := A + Vector2(c.L1, 0).rotated(u)
	return {"A": A, "B": Vector2(c.B[0], c.B[1]), "C": A + Vector2(c.C[0], c.C[1]).rotated(u), "D": A + Vector2(c.D[0], c.D[1]).rotated(u), "el": el, "G": el + Vector2(c.G[0], c.G[1]).rotated(w), "u": u}

func pose_crane() -> void:
	var c: Dictionary = d.cranes[0]
	var p := pts(c.pose[0], c.pose[1])
	var q := pts(crane.boom, crane.jib)
	var way := func(s: Dictionary) -> Array: return [(s.C - s.B).angle(), (s.G - s.D).rotated(-s.u).angle()]
	var r0: Array = way.call(p)
	var r1: Array = way.call(q)
	var to := {"slew": crane.slew - c.pose[3], "boom": crane.boom - c.pose[0], "jib": wrapf((crane.jib - crane.boom) - (c.pose[1] - c.pose[0]), -180, 180), "out1": (crane.out - c.pose[2]) / 2, "out2": (crane.out - c.pose[2]) / 2,
		"ram1": rad_to_deg(wrapf(r1[0] - r0[0], -PI, PI)), "rod1": (q.C - q.B).length() - (p.C - p.B).length(), "ram2": rad_to_deg(wrapf(r1[1] - r0[1], -PI, PI)), "rod2": (q.G - q.D).length() - (p.G - p.D).length()}
	for m in to:
		var nm: String = c.nodes[m]
		var ax := v3(d.moves[nm].axis).normalized()
		var t: Transform3D = rest[nm]
		n[nm].transform = Transform3D(t.basis, t.origin + ax * to[m]) if d.moves[nm].how == "slide" else Transform3D(Basis(ax, deg_to_rad(to[m])) * t.basis, t.origin)

func tip() -> Vector3:                                               # where the rope leaves the jib (in the world)
	var nm: String = d.cranes[0].nodes.hook
	return n[nm].get_parent().global_transform * rest[nm].origin

func work(f: String, way: float, dt: float) -> void:
	var c: Dictionary = d.cranes[0]
	match f:
		"slew": crane.slew += way * 14 * dt
		"boom": crane.boom = clampf(crane.boom + way * 9 * dt, -57, 74)
		"jib": crane.jib = clampf(crane.jib + way * 11 * dt, maxf(-45.0, crane.boom - 88), minf(180.0, crane.boom + 180))
		"out": crane.out = clampf(crane.out + way * .35 * dt, 0, 1.6 * c.k)
		"rope": crane.rope = clampf(crane.rope + way * .7 * dt, .30 * c.k, 14)

func heel() -> float:                                                # what hangs beside her leans her over: its moment against her own weight and GM
	if load_ == null or load_.get_meta("rests", false):
		return 0.0
	var side := (tip() - global_position).dot(Vector3(-sin(a), 0, -cos(a)))
	return -load_.get_meta("tonnes") * side / (d.kind.weight * d.kind.gm)

func hang(dt: float) -> void:                                        # hook, and what is on it, as a weight on a rope that keeps its length
	var from := tip()
	var was := hook_at
	hook_v += Vector3(0, -G, 0) * dt
	hook_v *= exp(-dt * .12)
	hook_at += hook_v * dt
	var low := -99.0
	if load_:
		low = sea.ground(hook_at.x, -hook_at.z, load_) + load_.get_meta("high") + .42 * d.cranes[0].k
	else:
		low = sea.ground(hook_at.x, -hook_at.z, null) + .1
	load_.set_meta("rests", hook_at.y <= low + .01) if load_ else null
	for i in 2:
		var r := hook_at - from
		if r.length() > crane.rope:
			hook_at = from + r.normalized() * crane.rope
		hook_at.y = maxf(hook_at.y, low)
	hook_v = (hook_at - was) / dt
	if hook_at.y <= low + .001:
		hook_v *= exp(-dt * 6)
	hook_v = hook_v.limit_length(12)
	var hk: Node3D = n[d.cranes[0].nodes.hook]
	var dir := (from - hook_at)
	var up := dir.normalized() if dir.length() > .01 else Vector3.UP
	var fwd := global_transform.basis.x
	var side := up.cross(fwd).normalized()
	var drop: float = .30 * d.cranes[0].k                            # the piece is drawn with this much rope over its ball
	hk.global_transform = Transform3D(Basis(side.cross(up).normalized(), up, side), hook_at + up * drop)
	rope_bar.global_transform = Transform3D(Basis(side.cross(up).normalized(), up, side).scaled_local(Vector3(1, maxf((from - hk.global_position).length(), .001), 1)), (from + hk.global_position) / 2)
	if load_:
		var h: float = load_.get_meta("high") + .42 * d.cranes[0].k
		load_.global_transform = Transform3D(Basis(Vector3.UP, load_.global_rotation.y), hook_at - up * h)

func take(things: Array) -> String:                                  # hook on what stands under the hook, or let it go
	if load_:
		load_.remove_meta("held")
		sea.let_go(load_)
		load_ = null
		return "let go"
	for q in things:
		var top: Vector3 = q.global_position + Vector3(0, q.get_meta("high") + .42 * d.cranes[0].k, 0)
		if Vector2(top.x - hook_at.x, top.z - hook_at.z).length() < 1.3 and absf(top.y - hook_at.y) < 1.3 and not q.has_meta("held"):
			q.reparent(sea)
			if q.has_meta("on"):
				q.remove_meta("on")
			q.set_meta("held", self)
			load_ = q
			hook_at = top
			crane.rope = maxf(crane.rope, (tip() - top).length())
			return "on the hook"
	return "nothing under the hook"
