# Study 0911, round 2: the app's sea in the game. The same 64 travelling waves (core/sea.py, handed over as numbers in sea.json) draw the water on the
# graphics card and are summed up here for what floats. Around it: three boats of the app, a quay, crates and a container to lift.
class_name Sea
extends Node3D

const TYPES := ["HARBOUR", "NORTH_SEA", "ATLANTIC", "STORM"]
const QUAY := [-30.0, 60.0, 12.0, 60.0, 2.6]                    # x0, x1, y0, y1, height
var game                                                          # main.gd: its files, camera, words
var kinds := {}
var kind := "NORTH_SEA"
var rows := []                                                    # [amp, dx, dy, k, phase, omega, ...]
var lam := 0.0
var t := 0.0
var mat := ShaderMaterial.new()
var levels := []
var boats := []
var who := 0
var things := []
var foam: SubViewport
var paint: Node2D
var trail := []                                                   # per boat [[x, y, heading, speed, time], ...]
var yaw := 0.6
var pitch := -0.22
var dist := 1.0
var words := ""
var busy := false
var sky_light := 1.0

const WAVES := """
uniform vec4 wa[64]; uniform vec4 wb[64]; uniform float lam;
// height, push and slopes of the waves long enough for `cell` metres, at the rest point p
void waves(vec2 p, float cell, out float h, out vec2 push, out vec2 grad, out vec3 squeeze) {
	h = 0.0; push = vec2(0.0); grad = vec2(0.0); squeeze = vec3(0.0);
	for (int i = 0; i < 64; i++) {
		vec4 a = wa[i];
		float w = clamp(6.2832 / (a.w * cell) * .5 - 1.0, 0.0, 1.0);
		if (w <= 0.0 || a.x == 0.0) continue;
		float f = a.w * dot(a.yz, p) + wb[i].x, s = sin(f) * a.x * w, c = cos(f) * a.x * w;
		h += s; push += c * a.yz; grad += a.w * c * a.yz;
		squeeze -= a.w * s * vec3(a.y * a.y, a.y * a.z, a.z * a.z);
	}
	push *= lam; squeeze *= lam;
}
"""
const WATER := "shader_type spatial;\nrender_mode cull_back;\n" + WAVES + """
uniform vec2 mid; uniform float cell; uniform vec4 inner; uniform float level = 0.0;
uniform vec3 deep; uniform vec3 scatter; uniform float sigma; uniform vec2 cap; uniform vec4 capA[10]; uniform vec4 capB[10]; uniform vec4 capC[10];
uniform vec4 boat[4]; uniform vec4 boatB[4]; uniform sampler2D outline : filter_linear, repeat_disable;
uniform sampler2D wake : filter_linear, repeat_disable; uniform vec4 wake_at; uniform sampler2D noise : filter_linear_mipmap, repeat_enable; uniform float time;
varying vec2 rest; varying vec2 at; varying float up;
void vertex() {
	vec2 g = VERTEX.xz;                                            // whole cells from the middle
	vec2 p = mid + vec2(g.x, -g.y) * cell;
	float m = smoothstep(.70, .94, max(abs(g.x), abs(g.y)) / 64.0);  // towards the edge every second point slides onto the next one: no crack to the coarser ring
	vec2 odd = abs(mod(p / cell, 2.0));
	odd = min(odd, 2.0 - odd);
	p -= vec2(g.x < 0.0 ? -1.0 : 1.0, g.y > 0.0 ? -1.0 : 1.0) * step(.5, odd) * cell * m * -1.0;
	float h; vec2 push, grad; vec3 sq;
	vec2 far = abs(p - wake_at.xy);
	waves(p, max(.5, max(far.x, far.y) / 32.0), h, push, grad, sq);
	rest = p; at = p + push; up = h;
	VERTEX = vec3(at.x, h, -at.y);
	NORMAL = vec3(0.0, 1.0, 0.0);
}
float half_at(int b, float x) { return texture(outline, vec2((x - boatB[b].x) / (boatB[b].y - boatB[b].x), (float(b) + .5) / 4.0)).r; }
void fragment() {
	if (level > 0.0 && rest.x > inner.x && rest.x < inner.y && rest.y > inner.z && rest.y < inner.w) discard;
	float px = max(length(dFdx(rest)), length(dFdy(rest)));
	float white = 0.0;
	for (int b = 0; b < 4; b++) {                                  // no water inside a hull; foam along it
		if (boatB[b].y <= boatB[b].x) continue;
		vec2 q = at - boat[b].xy; q = vec2(dot(q, boat[b].zw), dot(q, vec2(-boat[b].w, boat[b].z)));
		if (q.x < boatB[b].x - 4.0 || q.x > boatB[b].y + 4.0 || abs(q.y) > 16.0) continue;
		float w = half_at(b, clamp(q.x, boatB[b].x, boatB[b].y));
		if (q.x > boatB[b].x && q.x < boatB[b].y && abs(q.y) < w - .06) discard;
		float off = length(vec2(max(0.0, max(boatB[b].x - q.x, q.x - boatB[b].y)), max(0.0, abs(q.y) - w)));
		white = max(white, (1.0 - smoothstep(.05, .5 + boatB[b].z * .18, off)) * (.45 + .06 * boatB[b].z));
	}
	float h; vec2 push, grad; vec3 sq;
	waves(rest, px, h, push, grad, sq);
	mat2 J = mat2(vec2(1.0 + sq.x, sq.y), vec2(sq.y, 1.0 + sq.z));   // the pushed surface's own slope
	grad = inverse(J) * grad;
	float F = 0.0;
	for (int i = 0; i < 64; i++) F += wb[i].y * sin(wa[i].w * dot(wa[i].yz, rest) + wb[i].x);
	for (int i = 0; i < 10; i++) F += capB[i].x * cos(dot(capA[i].xy, rest) + capA[i].w + capB[i].y * sin(dot(capC[i].xy, rest) + capC[i].w));
	float lace = texture(noise, at * .11 + vec2(time * .004)).r * .6 + texture(noise, at * .43).r * .4;
	float caps = .66 * smoothstep(cap.x, cap.x + 2.5 * cap.y, F) * step(cap.x, 90.0);
	vec2 wq = (at - wake_at.xy) / wake_at.z + .5;
	float wk = texture(wake, vec2(wq.x, 1.0 - wq.y)).r * step(abs(wq.x - .5), .5) * step(abs(wq.y - .5), .5);
	white = max(max(white, caps), wk);
	white = clamp(smoothstep(1.0 - white, 1.35 - white, lace + .25 * white) * 1.1, 0.0, .92) * step(.01, white);
	vec2 fine = (texture(noise, at * .9 + time * .05).rg + texture(noise, at.yx * 2.3 - time * .07).gb - 1.0) * .10 * clamp(1.0 - px * 3.0, 0.0, 1.0);
	vec3 n = normalize(vec3(-grad.x - fine.x, 1.0, grad.y + fine.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float lift = clamp(up / (3.0 * sigma) * .5 + .5, 0.0, 1.0);
	ALBEDO = mix(mix(deep * 1.6, scatter * 1.5, lift * lift), vec3(.80, .84, .85), white);
	ROUGHNESS = mix(clamp(.06 + px * .10, .06, .32), .75, white);
	SPECULAR = mix(.26, .15, white);
	METALLIC = 0.0;
}
"""

func setup(g) -> void:
	game = g
	kinds = game.js("sea.json")
	Engine.physics_ticks_per_second = 60
	mat.shader = Shader.new()
	mat.shader.code = WATER
	var grid := PlaneMesh.new()                                       # 128 x 128 cells, whole numbers
	grid.size = Vector2(128, 128)
	grid.subdivide_width = 127
	grid.subdivide_depth = 127
	for i in 8:
		var m := MeshInstance3D.new()
		m.mesh = grid
		var own: ShaderMaterial = mat.duplicate()
		own.set_shader_parameter("cell", .5 * pow(2, i))
		own.set_shader_parameter("level", float(i))
		m.material_override = own
		m.custom_aabb = AABB(Vector3(-9000, -30, -9000), Vector3(18000, 60, 18000))
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(m)
		levels.append(own)
	foam = SubViewport.new()
	foam.size = Vector2i(1024, 1024)
	foam.disable_3d = true
	foam.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	paint = Node2D.new()
	paint.draw.connect(draw_foam)
	foam.add_child(paint)
	add_child(foam)
	var fn := FastNoiseLite.new()
	fn.frequency = .02
	fn.fractal_octaves = 5
	var pics := []
	for q in 3:
		fn.seed = q + 3
		pics.append(fn.get_seamless_image(256, 256))
	var im := Image.create(256, 256, false, Image.FORMAT_RGB8)
	for j in 256:
		for i in 256:
			im.set_pixel(i, j, Color(pics[0].get_pixel(i, j).r, pics[1].get_pixel(i, j).r, pics[2].get_pixel(i, j).r))
	im.generate_mipmaps()
	all("noise", ImageTexture.create_from_image(im))
	all("wake", foam.get_texture())
	set_kind(game.opt.get("sea", "NORTH_SEA"))
	quay()
	for b in [["work_boat", 8.0, 6.6, 0.0], ["crew_boat", -20.0, -34.0, .25], ["supply_ship", 170.0, -130.0, 2.9]]:
		var boat := Boat.new()
		add_child(boat)
		boat.setup(game.glb(b[0] + "_near.glb"), game.js(b[0] + ".json"), self)
		boat.x = b[1]; boat.y = b[2]; boat.a = b[3]
		boats.append(boat)
		trail.append([])
	settle()
	var pic := Image.create(32, 4, false, Image.FORMAT_RF)
	for i in boats.size():
		for q in 32:
			pic.set_pixel(q, i, Color(boats[i].d.outline.half[q], 0, 0))
	all("outline", ImageTexture.create_from_image(pic))
	for q in [[Vector3(1.2, 1.0, 1.0), 14.0, 13.3, .8, Color(.55, .36, .12)], [Vector3(1.2, 1.0, 1.0), 16.6, 13.6, .8, Color(.12, .30, .50)], [Vector3(1.6, 1.3, 1.6), 19.8, 13.8, 1.4, Color(.45, .10, .06)], [Vector3(6.06, 2.59, 2.44), 34.0, 17.5, 9.0, Color(.10, .28, .22)]]:
		thing(q[0], q[1], q[2], q[3], q[4])

func all(nm: String, v) -> void:
	for m in levels:
		m.set_shader_parameter(nm, v)

func set_kind(k: String) -> void:
	kind = k
	var s: Dictionary = kinds[k]
	rows = s.rows
	lam = s.lam
	all("lam", lam)
	all("sigma", maxf(s.sigma, .01))
	all("deep", Vector3(s.deep[0], s.deep[1], s.deep[2]))
	all("scatter", Vector3(s.scatter[0], s.scatter[1], s.scatter[2]))
	all("cap", Vector2(s.caps.at, s.caps.edge) if s.caps else Vector2(99, 1))
	var A := []
	for i in 64:
		var r: Array = rows[i] if i < rows.size() else [0, 1, 0, 1, 0, 0, 0]
		A.append(Vector4(r[0], r[1], r[2], r[3]))
	all("wa", A)
	send()

func send() -> void:                                                 # the waves' moment, the boats' places
	var B := []
	for i in 64:
		var r: Array = rows[i] if i < rows.size() else [0, 1, 0, 1, 0, 0, 0]
		B.append(Vector4(fposmod(r[4] - r[5] * t, TAU), r[6], 0, 0))
	all("wb", B)
	var s: Dictionary = kinds[kind]
	var cA := []; var cB := []; var cC := []
	for i in 10:
		var c: Array = s.caps.terms[i] if s.caps and i < s.caps.terms.size() else [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
		cA.append(Vector4(c[0], c[1], 0, fposmod(c[2] * t + c[3], TAU)))
		cB.append(Vector4(c[4], c[5], 0, 0))
		cC.append(Vector4(c[6], c[7], 0, fposmod(c[8] * t + c[9], TAU)))
	all("capA", cA); all("capB", cB); all("capC", cC)
	all("time", fmod(t, 1000.0))
	var P := []; var Q := []
	for i in 4:
		if i < boats.size():
			var b: Boat = boats[i]
			P.append(Vector4(b.x, b.y, cos(b.a), sin(b.a)))
			Q.append(Vector4(b.d.outline.x0, b.d.outline.x1, absf(b.v), 0))
		else:
			P.append(Vector4(0, 0, 1, 0)); Q.append(Vector4(0, 0, 0, 0))
	all("boat", P); all("boatB", Q)
	if game.cam:                                                      # eight rings of squares round the camera, each twice as coarse as the last
		var c: Vector3 = game.cam.global_position
		var f := -game.cam.global_transform.basis.z as Vector3
		var ax := c.x + f.x * minf(c.y, 60) * .8
		var ay := -(c.z + f.z * minf(c.y, 60) * .8)
		var inner := Vector4()
		for i in 8:
			var cell := .5 * pow(2, i)
			var mid := Vector2(roundf(ax / (2 * cell)) * 2 * cell, roundf(ay / (2 * cell)) * 2 * cell)
			levels[i].set_shader_parameter("mid", mid)
			levels[i].set_shader_parameter("inner", inner)
			inner = Vector4(mid.x - 63 * cell, mid.x + 63 * cell, mid.y - 63 * cell, mid.y + 63 * cell)     # (one square of overlap: no thin gap between two rings)
		var w := Vector2(roundf(ax / .5) * .5, roundf(ay / .5) * .5)
		all("wake_at", Vector4(w.x, w.y, 512, 0))
		paint.set_meta("mid", w)

func sum(px: float, py: float) -> PackedFloat64Array:               # height, push, its slopes at a rest point
	var h := 0.0; var dx := 0.0; var dy := 0.0; var xx := 0.0; var xy := 0.0; var yy := 0.0
	for r in rows:
		var f: float = r[3] * (r[1] * px + r[2] * py) + r[4] - r[5] * t
		var s: float = r[0] * sin(f)
		var c: float = r[0] * cos(f)
		h += s
		dx += r[1] * c
		dy += r[2] * c
		s *= r[3]
		xx -= r[1] * r[1] * s
		xy -= r[1] * r[2] * s
		yy -= r[2] * r[2] * s
	return PackedFloat64Array([h, dx * lam, dy * lam, xx * lam, xy * lam, yy * lam])

func rest(px: float, py: float, steps := 2) -> Vector2:             # which water stands at a place (Newton, as the app)
	var qx := px
	var qy := py
	for i in steps:
		var s := sum(qx, qy)
		var ex := qx + s[1] - px
		var ey := qy + s[2] - py
		var a := 1.0 + s[3]
		var d := 1.0 + s[5]
		var det := a * d - s[4] * s[4]
		qx -= (d * ex - s[4] * ey) / det
		qy -= (a * ey - s[4] * ex) / det
	return Vector2(qx, qy)

func height(px: float, py: float, steps := 2) -> float:
	var q := rest(px, py, steps)
	return sum(q.x, q.y)[0]

func settle() -> void:
	for b in boats:
		b.v = 0.0
		var w: Array = b.wanted()
		b.z = w[0]; b.pitch = w[1]; b.roll = w[2]
		b.vz = 0.0; b.vp = 0.0; b.vr = 0.0
		b.last = []
		b.place()

# --- the quay and what one lifts ---

func quay() -> void:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(.40, .39, .37)
	m.roughness = .95
	var black := StandardMaterial3D.new()
	black.albedo_color = Color(.02, .02, .02)
	block(Vector3(QUAY[1] - QUAY[0], 12, QUAY[3] - QUAY[2]), Vector3((QUAY[0] + QUAY[1]) / 2, QUAY[4] - 6, -(QUAY[2] + QUAY[3]) / 2), m)
	for i in 10:
		block(Vector3(.5, 2.2, .45), Vector3(QUAY[0] + 5 + i * 9, QUAY[4] - 1.5, -(QUAY[2] - .22)), black)
		block(Vector3(.35, .45, .35), Vector3(QUAY[0] + 9 + i * 9, QUAY[4] + .22, -(QUAY[2] + .6)), black)
	var truck: Node3D = game.glb("truck_square_near.glb")
	var semi: Node3D = game.glb("curtain_near.glb")
	var hk: Dictionary = game.js("truck_square.json").couplings
	add_child(truck)
	add_child(semi)
	truck.position = Vector3(4, QUAY[4], -26)
	semi.position = Vector3(4 + hk.fifth_wheel[0] - 6.32, QUAY[4], -26)
	for s in ["door_rl", "door_rr"]:
		var x: Node3D = semi.find_child(s, true, false)
		x.rotation.y = deg_to_rad(-250.0 if s.ends_with("rl") else 250.0)

func block(size: Vector3, at: Vector3, m: Material, parent: Node = self) -> MeshInstance3D:
	var x := MeshInstance3D.new()
	x.mesh = BoxMesh.new()
	x.mesh.size = size
	x.mesh.material = m
	x.position = at
	parent.add_child(x)
	return x

func thing(size: Vector3, px: float, py: float, tonnes: float, c: Color) -> void:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = .6
	var x := Node3D.new()                                             # its zero: the middle of its foot
	add_child(x)
	block(size, Vector3(0, size.y / 2, 0), m, x)
	var edge := m.duplicate()
	edge.albedo_color = c.darkened(.45)
	for sx in [-1, 1]:
		for sz in [-1, 1]:
			block(Vector3(.09, size.y + .02, .09), Vector3(sx * size.x / 2, size.y / 2, sz * size.z / 2), edge, x)
	x.set_meta("high", size.y + .05)
	x.set_meta("tonnes", tonnes)
	x.set_meta("sink", minf(size.y * .8, tonnes / (1.025 * size.x * size.z)))
	x.position = Vector3(px, QUAY[4], -py)
	things.append(x)

func ground(px: float, py: float, what) -> float:                   # what stands under a place: quay, a deck, the water
	var h := -99.0
	if what:
		h = height(px, py) - what.get_meta("sink")
	if px > QUAY[0] and px < QUAY[1] and py > QUAY[2] and py < QUAY[3]:
		h = maxf(h, QUAY[4])
	var b := deck(px, py)
	if b:
		h = maxf(h, deck_height(b, px, py))
	return h

func deck(px: float, py: float) -> Boat:
	for b in boats:
		var q: Vector3 = b.global_transform.affine_inverse() * Vector3(px, b.z + 1, -py)
		var D: Array = b.d.deck
		if D.size() == 5 and q.x > D[0] and q.x < D[1] and -q.z > D[2] and -q.z < D[3]:
			return b
	return null

func deck_height(b: Boat, px: float, py: float) -> float:
	var q: Vector3 = b.global_transform.affine_inverse() * Vector3(px, b.z, -py)
	return (b.global_transform * Vector3(q.x, b.d.deck[4], q.z)).y

func let_go(x: Node3D) -> void:
	x.set_meta("fall", 0.0)

func loose(dt: float) -> void:                                       # what nobody holds: falls, stands, floats, rides along on a deck
	for x in things:
		if x.has_meta("held") or x.has_meta("on"):
			continue
		var p: Vector3 = x.global_position
		var h := ground(p.x, -p.z, x)
		var fall: float = x.get_meta("fall", 0.0) + 9.81 * dt
		if p.y - fall * dt > h + .001:
			p.y -= fall * dt
		else:
			p.y = h if fall > 1.0 or p.y < h else lerpf(p.y, h, .2)
			fall = 0.0
			var b := deck(p.x, -p.z)
			if b and h > deck_height(b, p.x, -p.z) - .05:
				x.set_meta("on", b)
				x.reparent(b)
				x.position.y = b.d.deck[4]
				x.rotation = Vector3(0, x.rotation.y, 0)
				continue
		x.set_meta("fall", fall)
		x.global_position = p
		x.global_rotation = Vector3(0, x.global_rotation.y, 0)

# --- every step ---

func step(dt: float) -> void:
	t += dt
	for i in boats.size():
		var b: Boat = boats[i]
		var was := Vector2(b.x, b.y)
		b.go(dt)
		if hits(b):                                                    # the quay stops her
			b.x = was.x; b.y = was.y
			b.v *= -.15
			b.turn = 0.0
			b.place()
		var T: Array = trail[i]
		if T.is_empty() or Vector2(T[-1][0] - b.x, T[-1][1] - b.y).length() > maxf(1.5, b.L * .06):
			T.append([b.x, b.y, b.a, absf(b.v), t])
			if T.size() > 160:
				T.pop_front()
	loose(dt)

func hits(b: Boat) -> bool:
	for q in [[b.d.outline.x1, 0.0], [b.d.outline.x1 * .8, 1.0], [b.d.outline.x1 * .8, -1.0], [0.0, 1.0], [0.0, -1.0], [b.d.outline.x0, 1.0], [b.d.outline.x0, -1.0]]:
		var ly: float = q[1] * b.B / 2
		var px: float = b.x + cos(b.a) * q[0] - sin(b.a) * ly
		var py: float = b.y + sin(b.a) * q[0] + cos(b.a) * ly
		if px > QUAY[0] and px < QUAY[1] and py > QUAY[2] - .4 and py < QUAY[3]:
			return true
	return false

func draw_foam() -> void:                                            # the wakes, seen from above: what the water's shader reads
	var mid: Vector2 = paint.get_meta("mid", Vector2.ZERO)
	var px := func(x: float, y: float) -> Vector2: return Vector2((x - mid.x) / 512.0 + .5, .5 - (y - mid.y) / 512.0) * 1024.0
	paint.draw_rect(Rect2(0, 0, 1024, 1024), Color.BLACK)
	for i in boats.size():
		var T: Array = trail[i]
		var b: Boat = boats[i]
		for k in range(1, T.size()):
			var P: Array = T[k - 1]
			var Q: Array = T[k]
			var s := func(R: Array) -> Array:
				var age: float = t - R[4]
				var fast: float = clampf(R[3] / 5.0, 0, 1)
				return [b.B * .42 + age * .22, clampf(1.0 - age / (10.0 + 4.0 * R[3]), 0, 1) * fast]
			var u: Array = s.call(P)
			var w: Array = s.call(Q)
			if u[1] <= 0 and w[1] <= 0:
				continue
			var back: float = b.d.outline.x0
			var e := func(R: Array, side: float) -> Vector2: return px.call(R[0] + cos(R[2]) * back - sin(R[2]) * side, R[1] + sin(R[2]) * back + cos(R[2]) * side)
			for side in [-1.0, 1.0]:                                      # strong in the middle and along both edges
				for q in [[0.0, .5, .62, .30], [.5, 1.0, .30, .55], [1.0, 1.25, .55, 0.0]]:
					var c0 := Color(u[1] * q[2], 0, 0)
					var c1 := Color(u[1] * q[3], 0, 0)
					var c2 := Color(w[1] * q[3], 0, 0)
					var c3 := Color(w[1] * q[2], 0, 0)
					var pp := PackedVector2Array([e.call(P, side * u[0] * q[0]), e.call(P, side * u[0] * q[1]), e.call(Q, side * w[0] * q[1]), e.call(Q, side * w[0] * q[0])])
					if pp[0].distance_squared_to(pp[1]) + pp[2].distance_squared_to(pp[3]) > .01:
						paint.draw_primitive(pp.slice(0, 3), PackedColorArray([c0, c1, c2]), PackedVector2Array())
						paint.draw_primitive(PackedVector2Array([pp[0], pp[2], pp[3]]), PackedColorArray([c0, c2, c3]), PackedVector2Array())

func keys(dt: float) -> void:
	var k := func(a: int) -> float: return 1.0 if Input.is_physical_key_pressed(a) else 0.0
	for i in boats.size():
		if i != who:
			boats[i].gas = 0.0 if i < 2 else .45                        # the supply ship goes her rounds
			boats[i].helm = 0.0 if i < 2 else .25
	var b: Boat = boats[who]
	b.gas = move_toward(b.gas, k.call(KEY_W) + k.call(KEY_UP) - k.call(KEY_S) - k.call(KEY_DOWN), dt * 1.2)
	b.helm = move_toward(b.helm, k.call(KEY_A) + k.call(KEY_LEFT) - k.call(KEY_D) - k.call(KEY_RIGHT), dt * 1.5)
	if b.crane:
		b.work("slew", k.call(KEY_J) - k.call(KEY_L), dt)
		b.work("boom", k.call(KEY_I) - k.call(KEY_K), dt)
		b.work("jib", k.call(KEY_U) - k.call(KEY_O), dt)
		b.work("out", k.call(KEY_M) - k.call(KEY_N), dt)
		b.work("rope", k.call(KEY_F) - k.call(KEY_R), dt)

func key(e: InputEventKey) -> void:
	match e.physical_keycode:
		KEY_TAB:
			who = (who + 1) % boats.size()
			dist = 1.0
			words = ""
		KEY_SPACE:
			var o: Dictionary = boats[who].open
			var on := 0.0
			for m in o:
				on = maxf(on, o[m][1])
			for m in o:
				if m != "mob":
					o[m][1] = 1.0 - on
		KEY_H:
			if boats[who].crane:
				words = boats[who].take(things)
		KEY_G:
			set_kind(TYPES[(TYPES.find(kind) + 1) % TYPES.size()])

func look() -> void:
	var b: Boat = boats[who]
	var r: float = b.d.kind.length * 1.25 * dist
	var mid := Vector3(b.x, b.z * .5 + b.d.size.height * .22, -b.y)
	var q := Basis(Vector3.UP, b.a - PI / 2 + yaw) * Basis(Vector3.RIGHT, pitch)
	var eye := mid + q * Vector3(0, 0, r)
	eye.y = maxf(eye.y, height(eye.x, -eye.z) + 1.0)
	game.cam.look_at_from_position(eye, mid)

func hud() -> String:
	var b: Boat = boats[who]
	var s := "%s:  W S ahead / astern   A D helm   %.1f knots   rolls %.0f°\n" % [["WORK BOAT WITH CRANE", "CREW BOAT", "SUPPLY SHIP WITH CRANE"][who], b.v / .5144, rad_to_deg(b.roll)]
	if b.crane:
		s += "CRANE:  J L turn   I K boom   U O jib   N M shorter / longer   R F hook up / down   H hook on / let go   %s%s\n" % [words, "   (%.1f t on the hook)" % b.load_.get_meta("tonnes") if b.load_ else ""]
	return s + "Tab next boat   Space doors   G sea: %s (waves %.1f m)   mouse looks (click first), wheel nearer / further   Esc stop" % [kinds[kind].title, kinds[kind].hs]
