# Study 0911, task "the app's assets, motions, maps and buildings in a game engine": one square of an invented map, a forklift whose mast
# you move, a truck with its trailer, a hall with doors that open and its overhead crane, a film from the app. All of it is read at the start
# from the folder "assets" (made by tasks/0911/proto/*.py); this program holds no code of the app.   Fresing (x, y, z) = Godot (x, z, -y).
extends Node3D

const HALL := Vector3(36, 9, 19)
var A := ""                      # the assets folder
var opt := {"map": "village"}
var map := {}
var H := PackedFloat32Array()    # heights, metres
var nx := 0
var ny := 0
var x0 := 0.0
var y0 := 0.0
var times := {}
var cam: Camera3D
var env: Environment
var fork: Machine
var fork_body: AnimatableBody3D
var truck: Node3D
var trailer: Node3D
var tinfo := {}
var hall: Node3D
var hall_model: Node3D
var hall_joints := []            # {id, kind, axis, origin, limits, v, want, nodes: [[node, rest]]}
var film: Node3D
var walker: CharacterBody3D
var who := "fork"
var yaw := 0.0
var pitch := -0.25
var dist := 1.0
var drive := {"fork": {"v": 0.0, "s": 0.0, "x": 0.0, "y": 0.0, "a": 0.0}, "truck": {"v": 0.0, "s": 0.0, "x": 0.0, "y": 0.0, "a": 0.0, "t": 0.0}}
var lines := []
var traffic: MultiMeshInstance3D
var cars := []                   # [line, place, direction, speed]
var hud: Label
var busy := false                # a check, a measuring run or pictures: no keys
var spin := {}

static func v3(a) -> Vector3:
	return Vector3(a[0], a[2], -a[1])

func js(p: String):
	return JSON.parse_string(FileAccess.get_file_as_string(A + "/" + p))

func _ready() -> void:
	var t0 := Time.get_ticks_msec()
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=")
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	A = opt.get("assets", OS.get_executable_path().get_base_dir() + "/assets")
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED if opt.has("measure") else DisplayServer.VSYNC_ENABLED)
	map = js(opt.map + "/map.json")
	if map == null:
		OS.alert("The folder \"assets\" is not beside the program (or this map is not in it): " + A)
		get_tree().quit(1)
		return
	step("sky and light", light)
	step("ground", ground)
	step("roads, houses, water", things)
	step("plants", plants)
	if map.has("hall"):
		step("the hall", make_hall)
		step("the film from the app", make_film)
	step("forklift", make_fork)
	step("truck and trailer", make_truck)
	step("traffic", make_traffic)
	walker = CharacterBody3D.new()
	var cs := CollisionShape3D.new()
	cs.shape = CapsuleShape3D.new()
	cs.shape.radius = .28
	cs.shape.height = 1.78
	cs.position.y = .89
	walker.add_child(cs)
	walker.collision_layer = 0
	walker.collision_mask = 7
	add_child(walker)
	cam = Camera3D.new()
	cam.fov = 60
	cam.near = .08
	cam.far = 4000
	add_child(cam)
	cam.make_current()
	place_all()
	if not map.has("hall"):
		who = "truck"
	var layer := CanvasLayer.new()
	hud = Label.new()
	hud.position = Vector2(18, 12)
	hud.add_theme_font_size_override("font_size", 19)
	hud.add_theme_color_override("font_outline_color", Color(0, 0, 0, .8))
	hud.add_theme_constant_override("outline_size", 6)
	layer.add_child(hud)
	add_child(layer)
	times["all"] = (Time.get_ticks_msec() - t0) / 1000.0
	print("LOADED ", JSON.stringify(times))
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	busy = opt.has("check") or opt.has("measure") or opt.has("shots") or opt.has("play")
	for i in 3:
		await get_tree().physics_frame
	if opt.has("check"):
		check()
	if opt.has("shots"):
		await shots(opt.shots)
	if opt.has("measure"):
		await measure()
	if opt.has("play"):
		await play()
	if opt.has("check") or opt.has("shots") or opt.has("play"):
		get_tree().quit()

func step(words: String, f: Callable) -> void:
	var t := Time.get_ticks_msec()
	f.call()
	times[words] = (Time.get_ticks_msec() - t) / 1000.0

func glb(path: String) -> Node3D:
	var d := GLTFDocument.new()
	var s := GLTFState.new()
	var e := d.append_from_file(A + "/" + path, s)
	if e != OK:
		push_error("not read: %s (%s)" % [path, error_string(e)])
		return Node3D.new()
	var root := d.generate_scene(s)
	return root

func light() -> void:
	var sky := Sky.new()
	var m := ProceduralSkyMaterial.new()
	m.sky_top_color = Color(.20, .38, .66)
	m.sky_horizon_color = Color(.66, .74, .82)
	m.ground_horizon_color = Color(.62, .68, .72)
	m.ground_bottom_color = Color(.25, .26, .22)
	sky.sky_material = m
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.15
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_density = .00025
	env.fog_sky_affect = .15
	env.fog_light_color = Color(.68, .75, .82)
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.look_at_from_position(Vector3(-60, 75, 50), Vector3.ZERO)
	sun.light_energy = 1.7
	sun.light_color = Color(1, .95, .87)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 260

# --- the ground: one picture of heights, 64 m tiles in four levels drawn from it, a paint picture says which ground lies where ---

func ground() -> void:
	nx = int(map.shape[1])
	ny = int(map.shape[0])
	x0 = map.rect[0]
	y0 = map.rect[1]
	var raw := FileAccess.get_file_as_bytes(A + "/" + opt.map + "/heights.u16")
	H.resize(nx * ny)
	for i in nx * ny:
		H[i] = map.low + raw.decode_u16(i * 2) / 65535.0 * map.span
	var hm := ImageTexture.create_from_image(Image.create_from_data(nx, ny, false, Image.FORMAT_RF, H.to_byte_array()))
	var sh := HeightMapShape3D.new()                            # what one stands and drives on
	sh.map_width = nx
	sh.map_depth = ny
	var flip := PackedFloat32Array()
	for j in ny:
		flip.append_array(H.slice((ny - 1 - j) * nx, (ny - j) * nx))
	for i in flip.size():
		flip[i] /= map.step
	sh.map_data = flip
	var body := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	cs.shape = sh
	cs.scale = Vector3.ONE * float(map.step)
	body.add_child(cs)
	body.position = Vector3(x0 + (nx - 1) * map.step / 2.0, 0, -(y0 + (ny - 1) * map.step / 2.0))
	body.collision_layer = 1
	add_child(body)
	var pics := []
	var rel := []
	for s in map.slots:
		for k in [["", pics], ["_relief", rel]]:
			var im := Image.load_from_file(A + "/ground/" + s + k[0] + ".webp")
			im.convert(Image.FORMAT_RGBA8)
			im.generate_mipmaps()
			k[1].append(im)
	var ta := Texture2DArray.new()
	ta.create_from_images(pics)
	var tr := Texture2DArray.new()
	tr.create_from_images(rel)
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = GROUND
	mat.set_shader_parameter("heights", hm)
	mat.set_shader_parameter("pics", ta)
	mat.set_shader_parameter("relief", tr)
	for k in 2:
		var im := Image.load_from_file(A + "/" + opt.map + "/paint%d.png" % k)
		mat.set_shader_parameter("paint%d" % k, ImageTexture.create_from_image(im))
	mat.set_shader_parameter("corner", Vector2(x0, y0))
	mat.set_shader_parameter("grid", Vector2(nx, ny))
	mat.set_shader_parameter("cell", float(map.step))
	var T := 64.0 * float(map.step)
	var ends := [0.0, 130.0, 300.0, 700.0, 0.0]
	var tiles := []
	for q in 4:
		tiles.append(tile_mesh(T, 64 >> q, [.0, .12, .35, .9][q]))
	for iy in ceili((ny - 1) / 64.0):
		for ix in ceili((nx - 1) / 64.0):
			var lo := 1e9
			var hi := -1e9
			for j in range(iy * 64, mini(iy * 64 + 65, ny), 4):
				for i in range(ix * 64, mini(ix * 64 + 65, nx), 4):
					lo = minf(lo, H[j * nx + i])
					hi = maxf(hi, H[j * nx + i])
			for q in 4:
				var m := MeshInstance3D.new()
				m.mesh = tiles[q]
				m.material_override = mat
				m.position = Vector3(x0 + (ix + .5) * T, 0, -(y0 + (iy + .5) * T))
				m.custom_aabb = AABB(Vector3(-T / 2, lo - 4, -T / 2), Vector3(T, hi - lo + 6, T))
				m.visibility_range_begin = ends[q]
				m.visibility_range_end = ends[q + 1]
				add_child(m)

func tile_mesh(size: float, n: int, sink: float) -> ArrayMesh:       # a flat grid with a skirt; the shader lifts it. y = how far it sinks
	var V := PackedVector3Array()
	var I := PackedInt32Array()
	var w := n + 3
	for j in w:
		for i in w:
			var edge := i == 0 or j == 0 or i == w - 1 or j == w - 1
			V.append(Vector3((clampi(i - 1, 0, n) / float(n) - .5) * size, -sink - (2.0 if edge else 0.0), (clampi(j - 1, 0, n) / float(n) - .5) * size))
	for j in w - 1:
		for i in w - 1:
			var a := j * w + i
			I.append_array([a, a + 1, a + w, a + 1, a + w + 1, a + w])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = V
	arr[Mesh.ARRAY_INDEX] = I
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m

const GROUND := """
shader_type spatial;
render_mode cull_back;
uniform sampler2D heights : filter_linear, repeat_disable;
uniform sampler2D paint0 : filter_linear, repeat_disable;
uniform sampler2D paint1 : filter_linear, repeat_disable;
uniform sampler2DArray pics : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray relief : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec2 corner; uniform vec2 grid; uniform float cell;
varying vec2 at;
const float SIZE[8] = float[](2.6, 2.6, 2.6, 2.0, 4.0, 3.0, 2.6, 3.0);
float h(vec2 p) { return textureLod(heights, ((p - corner) / cell + .5) / grid, 0.0).r; }
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	at = vec2(w.x, -w.z);
	VERTEX.y += h(at);
	NORMAL = normalize(vec3(h(at - vec2(cell, 0)) - h(at + vec2(cell, 0)), 2.0 * cell, h(at + vec2(0, cell)) - h(at - vec2(0, cell))));
}
void fragment() {
	vec2 uv = ((at - corner) / cell + .5) / grid;
	vec4 a = texture(paint0, uv), b = texture(paint1, uv);
	float w[8] = float[](a.r, a.g, a.b, a.a, b.r, b.g, b.b, b.a);
	vec2 dx = dFdx(at), dy = dFdy(at);
	float best = 0.0; vec4 c[8]; float lev[8];
	for (int i = 0; i < 8; i++) {
		lev[i] = -9.0;
		if (w[i] > .02) {
			c[i] = textureGrad(pics, vec3(at / SIZE[i], float(i)), dx / SIZE[i], dy / SIZE[i]);
			lev[i] = w[i] + c[i].a * .45 * min(1.0, 4.0 * w[i]);
			best = max(best, lev[i]);
		}
	}
	vec3 col = vec3(0.0); vec2 lean = vec2(0.0); float sum = 0.0;
	for (int i = 0; i < 8; i++) {
		float k = max(0.0, lev[i] - best + .12);
		if (k > 0.0) {
			col += c[i].rgb * k; sum += k;
			lean += (textureGrad(relief, vec3(at / SIZE[i], float(i)), dx / SIZE[i], dy / SIZE[i]).rg - .5) * k;
		}
	}
	ALBEDO = col / sum;
	lean *= 2.2 / sum;
	ROUGHNESS = .92; SPECULAR = .25;
	vec3 n = inverse(mat3(VIEW_MATRIX)) * NORMAL;
	NORMAL = normalize(mat3(VIEW_MATRIX) * normalize(n + vec3(lean.x, 0.0, -lean.y)));
}
"""

func high(x: float, y: float) -> float:                        # the ground's height at Fresing x, y
	var fx := clampf((x - x0) / map.step, 0, nx - 1.001)
	var fy := clampf((y - y0) / map.step, 0, ny - 1.001)
	var i := int(fx)
	var j := int(fy)
	fx -= i
	fy -= j
	var k := j * nx + i
	return lerpf(lerpf(H[k], H[k + 1], fx), lerpf(H[k + nx], H[k + nx + 1], fx), fy)

func things() -> void:
	for f in ["roads", "houses", "water"]:
		var r := glb(opt.map + "/" + f + ".glb")
		add_child(r)
		if f == "roads":
			r.position.y = .03
		for m in r.find_children("*", "MeshInstance3D", true, false):
			if f != "houses":
				m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			else:
				solid(m)

func solid(m: MeshInstance3D) -> void:                         # its own triangles as what one bumps into
	var s := m.mesh.create_trimesh_shape()
	if s == null:
		return
	var b := StaticBody3D.new()
	var c := CollisionShape3D.new()
	c.shape = s
	b.add_child(c)
	b.collision_layer = 2
	m.add_child(b)

func plants() -> void:
	var r := glb(opt.map + "/plants.glb")
	var mesh := {}
	for m in r.find_children("*", "MeshInstance3D", true, false):
		mesh[String(m.name)] = m.mesh
	var P := FileAccess.get_file_as_bytes(A + "/" + opt.map + "/plants.f32").to_float32_array()
	var by := {}
	for i in P.size() / 6:
		var o := i * 6
		var k := Vector3i(floori(P[o] / 128.0), floori(P[o + 1] / 128.0), int(P[o + 5]))
		if not by.has(k):
			by[k] = []
		by[k].append(Transform3D(Basis(Vector3.UP, P[o + 3]).scaled(Vector3.ONE * P[o + 4]), Vector3(P[o], P[o + 2], -P[o + 1])))
	for k in by:
		var nm: String = map.plants.shapes[k.z]
		var c := Vector3.ZERO
		for t in by[k]:
			c += t.origin / by[k].size()
		for lev in [["_FAR", 0.0, 170.0], ["_VIEW", 170.0, 0.0]] if not nm.begins_with("bush") else [["_FAR", 0.0, 70.0], ["_VIEW", 70.0, 450.0]]:
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = mesh[nm.replace("_FAR", lev[0])]
			mm.instance_count = by[k].size()
			for i in by[k].size():
				mm.set_instance_transform(i, by[k][i].translated(-c))
			var mi := MultiMeshInstance3D.new()
			mi.multimesh = mm
			mi.position = c
			mi.visibility_range_begin = lev[1]
			mi.visibility_range_end = lev[2]
			if lev[1] > 0:
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
	r.free()

# --- the hall: the app's own web export (its looks baked in it) + the joints' list ---

const CURTAIN := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D pic : source_color, repeat_enable;
uniform vec4 tint : source_color = vec4(1.0);
uniform float top;
varying float y;
void vertex() { y = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y; }
void fragment() { if (y > top) discard; ALBEDO = texture(pic, UV).rgb * tint.rgb; ROUGHNESS = .5; METALLIC = .3; }
"""

func make_hall() -> void:
	hall = glb("hall.glb")
	add_child(hall)
	hall.position = v3([map.hall[0] - 18.0, map.hall[1] - 9.5, map.hall[2] + .02])
	hall_model = hall.find_child("Model", true, false)
	if hall_model == null:
		hall_model = hall
	var by := named(hall)
	var moving := {}
	for j in js("hall.joints.json").joints:
		var e := {"id": j.id, "kind": j.kind, "axis": Vector3(j.axis[0], j.axis[1], j.axis[2]), "origin": Vector3(j.origin[0], j.origin[1], j.origin[2]),
			"lo": j.limits[0], "hi": j.limits[1], "v": 0.0, "want": 0.0, "nodes": []}
		var mv: Array = j.moves.duplicate()
		if j.id.begins_with("Roller"):
			mv.append(j.id + " curtain")
		for m in mv:
			var x = by.get(key(m), by.get(key(m.trim_suffix(".001"))))
			if x == null:
				print("no node for ", m)
				continue
			e.nodes.append(x)
			if not moving.has(x):
				moving[x] = x.transform
			if m.ends_with("curtain"):
				var mi: MeshInstance3D = x.find_children("*", "MeshInstance3D", true, false)[0] if not x is MeshInstance3D else x
				var old: BaseMaterial3D = mi.get_active_material(0)
				var s := ShaderMaterial.new()
				s.shader = Shader.new()
				s.shader.code = CURTAIN
				s.set_shader_parameter("pic", old.albedo_texture)
				s.set_shader_parameter("tint", old.albedo_color)
				s.set_shader_parameter("top", hall.position.y + 3.62)
				mi.material_override = s
		hall_joints.append(e)
	hall.set_meta("rest", moving)
	for m in hall.find_children("*", "MeshInstance3D", true, false):
		var p: Node = m
		var moves := false
		while p != hall:
			moves = moves or moving.has(p)
			p = p.get_parent()
		if not moves:
			solid(m)
	for e in hall_joints:                                       # the doors themselves: a box that goes along
		if "door" in e.id:
			var b := StaticBody3D.new()
			b.collision_layer = 2
			var c := CollisionShape3D.new()
			var bx := BoxShape3D.new()
			var roll: bool = e.id.begins_with("Roller")
			bx.size = Vector3(4.5, 3.6, .1) if roll else Vector3(.9, 2.1, .06)
			c.shape = bx
			b.add_child(c)
			if roll:
				b.position = Vector3(.1, 3.6 / 2, -e.origin.y)
				b.rotation.y = PI / 2
				hall.add_child(b)
				e["body"] = b
				e["rest"] = b.position
			else:
				var leaf: MeshInstance3D = e.nodes[0].find_children("*", "MeshInstance3D", true, false)[0] if not e.nodes[0] is MeshInstance3D else e.nodes[0]
				var box := leaf.get_aabb()
				bx.size = box.size
				b.position = box.get_center()
				leaf.add_child(b)
	var lamp := OmniLight3D.new()                               # two lamps are enough for a trial
	lamp.position = Vector3(10, 7, -9.5)
	lamp.omni_range = 22
	lamp.light_energy = 5
	hall.add_child(lamp)
	var l2 := lamp.duplicate()
	l2.position.x = 27
	hall.add_child(l2)
	pose_hall()

func named(root: Node) -> Dictionary:
	var out := {}
	var todo := [root]
	while todo:
		var x: Node = todo.pop_back()
		if not out.has(String(x.name)):
			out[String(x.name)] = x
		todo.append_array(x.get_children())
	return out

func key(nm: String) -> String:                               # a name of the app as unpack.py wrote it
	return nm.replace(".", "_").replace(":", "_").replace("/", "_").replace("@", "_").replace("%", "_").replace("\"", "_")

func pose_hall() -> void:
	var rest: Dictionary = hall.get_meta("rest")
	var M := {}
	for e in hall_joints:
		for x in e.nodes:
			var t := Transform3D(Basis(), e.axis * e.v) if e.kind == "slide" else Transform3D(Basis(), e.origin) * Transform3D(Basis(e.axis.normalized(), e.v), Vector3.ZERO) * Transform3D(Basis(), -e.origin)
			M[x] = M.get(x, Transform3D()) * t
		if e.has("body"):
			e.body.position = e.rest + Vector3(0, e.v, 0)
	for x in M:
		x.transform = M[x] * rest[x]
	for e in hall_joints:                                       # the hoist rope: stretched from its top, like a chain
		if e.id.ends_with("hoist"):
			var rope = hall_find("Hoist rope")
			if rope:
				var top := 5.65
				var long := 1.15
				var k: float = (long + e.v) / long
				rope.transform = Transform3D(Basis(), Vector3(0, 0, top)) * Transform3D(Basis().scaled(Vector3(1, 1, k)), Vector3.ZERO) * Transform3D(Basis(), Vector3(0, 0, -top)) * rope.transform

func hall_find(nm: String):
	for e in hall_joints:
		for x in e.nodes:
			if String(x.name).begins_with(nm.replace(" ", "_")) or String(x.name).begins_with(nm):
				return x
	return null

func make_film() -> void:
	film = glb("crane.glb")
	add_child(film)
	film.position = v3([map.hall[0] - 29.0, map.hall[1] + 14.0, map.hall[2] + .02])
	var p: AnimationPlayer = film.find_children("*", "AnimationPlayer", true, false)[0]
	p.get_animation("Film").loop_mode = Animation.LOOP_LINEAR
	p.play("Film")

# --- machines ---

func make_fork() -> void:
	fork = Machine.new()
	add_child(fork)
	fork.setup(glb("forklift_near.glb"), js("forklift.machine.json"))
	fork_body = AnimatableBody3D.new()                          # the forks as something that carries
	fork_body.collision_layer = 8
	fork_body.collision_mask = 16
	fork_body.top_level = true
	for b in [[Vector3(1.15, .045, .12), Vector3(1.135 - .055, -.265, .30)], [Vector3(1.15, .045, .12), Vector3(1.135 - .055, -.265, -.30)], [Vector3(.06, 1.0, 1.2), Vector3(.49 - .055, .24, 0)]]:
		var c := CollisionShape3D.new()
		c.shape = BoxShape3D.new()
		c.shape.size = b[0]
		c.position = b[1]
		fork_body.add_child(c)
	var pm := PhysicsMaterial.new()
	pm.friction = 1.0
	fork_body.physics_material_override = pm
	add_child(fork_body)
	for i in 3:
		pallet(i)

func pallet(i: int) -> void:
	var b := RigidBody3D.new()
	b.mass = 350
	b.collision_layer = 16
	b.collision_mask = 1 | 2 | 8 | 16
	b.name = "pallet%d" % i
	b.physics_material_override = PhysicsMaterial.new()
	b.physics_material_override.friction = 1.0
	var wood := StandardMaterial3D.new()
	wood.albedo_color = Color(.62, .47, .30)
	var load_ := StandardMaterial3D.new()
	load_.albedo_color = [Color(.45, .36, .25), Color(.16, .32, .5), Color(.5, .5, .48)][i]
	for r in [[Vector3(.8, .03, 1.2), .129, 0.0, wood], [Vector3(.8, .114, .10), .057, -.55, wood], [Vector3(.8, .114, .10), .057, 0.0, wood], [Vector3(.8, .114, .10), .057, .55, wood], [Vector3(.76, .8, 1.14), .544, 0.0, load_]]:
		var c := CollisionShape3D.new()
		c.shape = BoxShape3D.new()
		c.shape.size = r[0]
		c.position = Vector3(0, r[1], r[2])
		b.add_child(c)
		var m := MeshInstance3D.new()
		m.mesh = BoxMesh.new()
		m.mesh.size = r[0]
		m.mesh.material = r[3]
		m.position = c.position
		b.add_child(m)
	add_child(b)

func make_truck() -> void:
	tinfo = js("truck.info.json")
	truck = glb("truck_near.glb")
	trailer = glb("trailer_near.glb")
	add_child(truck)
	add_child(trailer)
	var legs := trailer.find_child("legs", true, false)
	if legs:
		legs.visible = true

func place_all() -> void:
	if map.has("hall"):
		var x: float = map.hall[0] - 18.0
		var y: float = map.hall[1] - 9.5
		drive.fork.merge({"x": x - 6.0, "y": y + 14.25, "a": 0.0}, true)
		drive.truck.merge({"x": x - 9.0, "y": y + 2.0, "a": PI / 2, "t": PI / 2}, true)
		for i in 3:
			var q := [Vector2(x - 1.6, y + 14.25), Vector2(x + 9, y + 14.25), Vector2(x + 14, y + 12.0)][i] as Vector2
			get_node("pallet%d" % i).position = Vector3(q.x, map.hall[2] + .06, -q.y)
		walker.position = Vector3(x - 5, map.hall[2] + .3, -(y + 10.35))
	else:
		var L: Array = longest().points
		var p: Array = L[8]
		var q: Array = L[9]
		var a := atan2(q[1] - p[1], q[0] - p[0])
		drive.truck.merge({"x": p[0], "y": p[1], "a": a, "t": a}, true)
		drive.fork.merge({"x": p[0] + 9 * cos(a), "y": p[1] + 9 * sin(a), "a": a}, true)
		walker.position = Vector3(p[0], high(p[0], p[1]) + 1, -p[1] - 4)
		for i in 3:
			get_node("pallet%d" % i).position = Vector3(p[0] + 14 * cos(a) + i * 2, high(p[0], p[1]) + .5, -(p[1] + 14 * sin(a)))
	drive.fork.v = 0.0
	drive.truck.v = 0.0
	seat("fork")
	seat("truck")

func longest() -> Dictionary:
	var best: Dictionary = lines[0]
	for l in lines:
		if l.points.size() > best.points.size():
			best = l
	return best

func stand(x: float, y: float, a: float, front: float, back: float, half: float) -> Transform3D:   # four wheels on the ground
	var f := Vector2(cos(a), sin(a))
	var l := Vector2(-f.y, f.x)
	var p := Vector2(x, y)
	var h := []
	for q in [p + f * front + l * half, p + f * front - l * half, p + f * back + l * half, p + f * back - l * half]:
		h.append(high(q.x, q.y))
	var hf: float = (h[0] + h[1]) / 2
	var hb: float = (h[2] + h[3]) / 2
	var X := Vector3(f.x * (front - back), hf - hb, -f.y * (front - back)).normalized()
	var L := Vector3(l.x * 2 * half, (h[0] - h[1] + h[2] - h[3]) / 2, -l.y * 2 * half).normalized()
	var U := X.cross(-L).normalized() * -1.0
	U = L.cross(X).normalized()
	if U.y < 0:
		U = -U
	var Z := X.cross(U).normalized()
	return Transform3D(Basis(X, U, Z), Vector3(x, lerpf(hf, hb, front / (front - back)) if front != back else hf, -y))

func seat(k: String) -> void:
	var d: Dictionary = drive[k]
	if k == "fork":
		fork.global_transform = stand(d.x, d.y, d.a, 0.0, -2.03, .59)
	else:
		truck.global_transform = stand(d.x, d.y, d.a, 0.0, -3.5, 1.0)
		var hk := truck.global_transform * v3(tinfo.truck.couplings.fifth_wheel)
		var pin := 6.32 + 1.31
		var f := Vector3(cos(d.t), 0, -sin(d.t))
		var ax := hk - f * pin
		var h := high(ax.x, -ax.z)
		var up := (hk.y - 1.15) - h
		var X := Vector3(f.x * pin, up, f.z * pin).normalized()
		var side := X.cross(Vector3.UP).normalized()
		var B := Basis(X, side.cross(X).normalized(), side)
		trailer.global_transform = Transform3D(B, hk - B * Vector3(6.32, 1.15, 0))

func hits(k: String, was: Dictionary) -> bool:                # a box over the machine against walls, doors, houses
	var sp := get_world_3d().direct_space_state
	var rows := []
	if k == "fork":
		rows = [[fork, Vector3(3.0, 1.5, 1.2), Vector3(-1.0, 1.15, 0)]]
	else:
		rows = [[truck, Vector3(5.6, 2.6, 2.4), Vector3(-1.3, 2.0, 0)], [trailer, Vector3(13.2, 2.6, 2.4), Vector3(1.1, 2.3, 0)]]
	for r in rows:
		var q := PhysicsShapeQueryParameters3D.new()
		q.shape = BoxShape3D.new()
		q.shape.size = r[1]
		q.transform = r[0].global_transform * Transform3D(Basis(), r[2])
		q.collision_mask = 2
		if sp.intersect_shape(q, 1).size():
			return true
	return false

func go(k: String, gas: float, turn: float, dt: float) -> void:
	var d: Dictionary = drive[k]
	var fast: float = 5.0 if k == "fork" else 22.0
	var acc: float = 2.5 if k == "fork" else 1.6
	if gas * d.v < 0:
		acc *= 3
	var want := gas * (fast if gas > 0 else (fast if k == "fork" else 3.0))
	d.v = move_toward(d.v, want, (acc if gas else acc * 1.2) * dt)
	var most: float = deg_to_rad(68.0 if k == "fork" else lerpf(42.0, 5.0, clampf(absf(d.v) / 22.0, 0, 1)))
	d.s = move_toward(d.s, turn * most, (1.6 if k == "fork" else .7) * dt)
	var was := d.duplicate()
	var L: float = 2.03 if k == "fork" else 3.5
	var ds: float = d.v * dt
	if k == "fork":                                             # the rear wheels steer: the front axle's middle rolls
		d.a += ds * tan(d.s) / L
		d.x += cos(d.a) * ds
		d.y += sin(d.a) * ds
	else:                                                       # the front wheels steer: the rear axle's middle rolls
		var rx: float = d.x - cos(d.a) * L + cos(d.a) * ds
		var ry: float = d.y - sin(d.a) * L + sin(d.a) * ds
		var hx: float = d.x + cos(d.a) * -2.92
		var hy: float = d.y + sin(d.a) * -2.92
		d.a += ds * tan(d.s) / L
		d.x = rx + cos(d.a) * L
		d.y = ry + sin(d.a) * L
		var mx: float = d.x + cos(d.a) * -2.92 - hx            # how far the fifth wheel went: the trailer's axles only roll
		var my: float = d.y + sin(d.a) * -2.92 - hy
		d.t += (-sin(d.t) * mx + cos(d.t) * my) / 7.63
		if absf(angle_difference(d.t, d.a)) > deg_to_rad(80) and ds != 0:
			d.merge(was, true)
			d.v = 0.0
			ds = 0
	seat(k)
	if ds != 0 and hits(k, was):
		d.merge(was, true)
		d.v = 0.0
		seat(k)
		ds = 0
	spin[k] = spin.get(k, 0.0) + ds
	wheels(k)

func wheels(k: String) -> void:
	var d: Dictionary = drive[k]
	if k == "fork":
		for w in fork.info.wheels:
			fork.n[w.node].basis = Basis(Vector3.UP, d.s * w.get("steer", 0.0)) * Basis(Vector3.BACK, -spin.get(k, 0.0) / w.r)
	else:
		for t in [[truck, tinfo.truck], [trailer, tinfo.trailer]]:
			for ax in t[1].axles:
				for s in ["L", "R"]:
					var w: Node3D = t[0].find_child(ax.wheels[s], true, false)
					w.basis = Basis(Vector3.UP, d.s if ax.steered else 0.0) * Basis(Vector3.BACK, -spin.get(k, 0.0) / ax.r)

# --- traffic: the same truck and trailer in the far level, one mesh, one draw, its own colour each ---

func make_traffic() -> void:
	for l in js(opt.map + "/lines.json"):
		if l.points.size() > 14:
			lines.append(l)
	var r := glb("traffic.glb")
	var mesh: Mesh = r.find_children("*", "MeshInstance3D", true, false)[0].mesh
	var old: BaseMaterial3D = mesh.surface_get_material(0)
	var s := ShaderMaterial.new()
	s.shader = Shader.new()
	s.shader.code = "shader_type spatial; uniform sampler2D pic : source_color, filter_nearest; uniform sampler2D orm : filter_nearest; uniform float cell; varying vec3 own; void vertex() { own = COLOR.rgb; } void fragment() { ALBEDO = texture(pic, UV).rgb; if (abs(UV.x - cell) < .003) ALBEDO *= own; vec3 o = texture(orm, UV).rgb; ROUGHNESS = o.g; METALLIC = o.b; }"
	s.set_shader_parameter("pic", old.albedo_texture)
	s.set_shader_parameter("orm", old.roughness_texture)
	s.set_shader_parameter("cell", tinfo.combination.body_u)
	mesh.surface_set_material(0, s)
	traffic = MultiMeshInstance3D.new()
	traffic.multimesh = MultiMesh.new()
	traffic.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	traffic.multimesh.use_colors = true
	traffic.multimesh.mesh = mesh
	traffic.custom_aabb = AABB(Vector3(-2000, -200, -2000), Vector3(4000, 400, 4000))
	add_child(traffic)
	r.free()
	set_traffic(int(opt.get("trucks", "20")))

func set_traffic(k: int) -> void:
	seed(5)
	cars.clear()
	var long := 0.0
	for l in lines:
		long += l.points.size()
	for i in k:
		var p := randf() * long
		var j := 0
		while p > lines[j].points.size():
			p -= lines[j].points.size()
			j += 1
		cars.append([j, clampf(p * 4.0, 18, (lines[j].points.size() - 1) * 4.0), 1 if randf() < .5 else -1, randf_range(7, 14)])
	traffic.multimesh.instance_count = k
	for i in k:
		traffic.multimesh.set_instance_color(i, Color.from_hsv(randf(), randf_range(.2, .85), randf_range(.25, .8)).srgb_to_linear())
	move_traffic(0)

func on_line(l: Array, s: float, side: float) -> Vector2:
	var k := clampf(s / 4.0, 0, l.size() - 1.001)
	var i := int(k)
	var a := Vector2(l[i][0], l[i][1])
	var b := Vector2(l[i + 1][0], l[i + 1][1])
	var f := (b - a).normalized()
	return a.lerp(b, k - i) + Vector2(f.y, -f.x) * side

func move_traffic(dt: float) -> void:
	for i in cars.size():
		var c: Array = cars[i]
		var L: Array = lines[c[0]].points
		var end := (L.size() - 1) * 4.0
		c[1] += c[3] * dt
		if c[1] > end:
			c[1] = 14.0
			c[2] = -c[2]
		var s: float = c[1] if c[2] > 0 else end - c[1]
		var side: float = 1.55 * c[2]
		var f := on_line(L, s, side)
		var b := on_line(L, s - 11.0 * c[2], side)
		var pf := Vector3(f.x, high(f.x, f.y) + .035, -f.y)
		var pb := Vector3(b.x, high(b.x, b.y) + .035, -b.y)
		var X := (pf - pb).normalized()
		var Z := X.cross(Vector3.UP).normalized()
		traffic.multimesh.set_instance_transform(i, Transform3D(Basis(X, Z.cross(X), Z), pf))

# --- playing ---

func k(a: int) -> float:
	return 1.0 if Input.is_physical_key_pressed(a) else 0.0

func _physics_process(dt: float) -> void:
	if hud == null:
		return
	if not busy:
		var gas := k(KEY_W) + k(KEY_UP) - k(KEY_S) - k(KEY_DOWN)
		var turn := k(KEY_A) + k(KEY_LEFT) - k(KEY_D) - k(KEY_RIGHT)
		for v in ["fork", "truck"]:
			go(v, clampf(gas, -1, 1) if who == v else 0.0, clampf(turn, -1, 1) if who == v else 0.0, dt)
		if who == "fork":
			hand("lift", k(KEY_R) - k(KEY_F), dt)
			hand("tilt", k(KEY_Q) - k(KEY_E), dt)
		if who == "foot":
			walk(gas, -turn, dt)
		if hall:
			for e in hall_joints:
				if e.id.ends_with("bridge"):
					e.v = clampf(e.v + (k(KEY_L) - k(KEY_J)) * dt, e.lo, e.hi)
				elif e.id.ends_with("trolley"):
					e.v = clampf(e.v + (k(KEY_I) - k(KEY_K)) * .6 * dt, e.lo, e.hi)
				elif e.id.ends_with("hoist"):
					e.v = clampf(e.v + (k(KEY_O) - k(KEY_U)) * .4 * dt, e.lo, e.hi)
	if hall:
		for e in hall_joints:
			if "door" in e.id:
				e.v = move_toward(e.v, e.want, (.9 if e.kind == "slide" else 1.8) * dt)
		pose_hall()
	fork_body.global_transform = fork.n["forks"].global_transform
	move_traffic(dt)

func hand(f: String, way: float, dt: float) -> void:
	for x in fork.info.functions:
		if x.id == f and way:
			fork.value[f] = clampf(fork.value[f] + way * x.speed * dt, x.limits[0], x.limits[1])
			fork.pose()

func walk(gas: float, side: float, dt: float) -> void:
	var f := Vector3(-sin(yaw), 0, -cos(yaw))
	var r := Vector3(cos(yaw), 0, -sin(yaw))
	var v := (f * gas + r * side).limit_length(1) * (4.5 if k(KEY_SHIFT) else 1.8)
	walker.velocity = Vector3(v.x, walker.velocity.y - 9.8 * dt, v.z)
	walker.move_and_slide()

func _unhandled_input(e: InputEvent) -> void:
	if busy or hud == null:
		return
	if e is InputEventMouseMotion and (Input.mouse_mode == Input.MOUSE_MODE_CAPTURED):
		yaw -= e.relative.x * .003
		pitch = clampf(pitch - e.relative.y * .003, -1.4, 1.2 if who == "foot" else .1)
	elif e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_LEFT:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		elif e.button_index == MOUSE_BUTTON_WHEEL_UP:
			dist = maxf(.35, dist * .9)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			dist = minf(6, dist * 1.1)
	elif e is InputEventKey and e.pressed and not e.echo:
		match e.physical_keycode:
			KEY_TAB:
				who = {"fork": "truck", "truck": "foot", "foot": "fork"}[who]
				yaw = 0.0
				pitch = -.25 if who != "foot" else 0.0
			KEY_SPACE:
				open_doors()
			KEY_T:
				set_traffic(20 if cars.size() >= 1280 else cars.size() * 2)
			KEY_BACKSPACE:
				place_all()
			KEY_ESCAPE:
				if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
					Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
				else:
					get_tree().quit()

func open_doors() -> void:                                    # the doors near where one is
	if hall == null:
		return
	var p: Vector3 = walker.global_position if who == "foot" else (fork.global_position if who == "fork" else truck.global_position)
	for e in hall_joints:
		if "door" in e.id:
			var o: Vector3 = hall.global_transform * v3([e.origin.x, e.origin.y, 1.0])
			if o.distance_to(p) < (9.0 if e.kind == "slide" else 3.0):
				e.want = e.hi if e.want == 0.0 else 0.0

func look() -> void:
	if who == "foot":
		cam.global_transform = Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch), walker.global_position + Vector3(0, 1.65, 0))
		return
	var n: Node3D = fork if who == "fork" else truck
	var d: Dictionary = drive[who]
	var r := (6.0 if who == "fork" else 17.0) * dist
	var mid := n.global_transform * (Vector3(.2, 1.3, 0) if who == "fork" else Vector3(-5, 2.0, 0))
	var b := Basis(Vector3.UP, d.a - PI / 2 + yaw + (.5 if who == "fork" else .3)) * Basis(Vector3.RIGHT, pitch)
	var eye := mid + b * Vector3(0, 0, r)
	eye.y = maxf(eye.y, high(eye.x, -eye.z) + .4)
	cam.look_at_from_position(eye, mid)

func _process(_dt: float) -> void:
	if hud == null or busy:
		return
	look()
	var card := get_viewport().get_viewport_rid()
	hud.text = "%d pictures/s   %d draw calls   %.2f million triangles   card %.1f ms   %d trucks on the road\n" % [Engine.get_frames_per_second(), Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.viewport_get_measured_render_time_gpu(card), cars.size()]
	hud.text += {"fork": "FORKLIFT:  W A S D drive   R / F forks up / down   Q / E mast back / forward", "truck": "TRUCK:  W A S D drive   %d km/h" % absf(drive.truck.v * 3.6), "foot": "ON FOOT:  W A S D walk   Shift faster   mouse looks (click first)"}[who]
	hud.text += "\nTab next machine / on foot   Space open or shut the doors near you   J L I K U O overhead crane   T more trucks   Backspace start again   Esc stop"

# --- a check, pictures, a measuring run ---

func check() -> void:
	var worst := {}
	fork.global_transform = Transform3D()
	for r in js("forklift.check.json"):
		fork.value.lift = r.lift
		fork.value.tilt = r.tilt
		fork.pose()
		for i in r.rest.size():
			var off: float = (fork.n[r.node].global_transform * v3(r.rest[i])).distance_to(v3(r.world[i])) * 1000
			worst[r.node] = maxf(worst.get(r.node, 0.0), off)
	print("CHECK forklift, largest distance to the app in mm: ", JSON.stringify(worst))
	var c: Dictionary = js("crane.joints.json")
	var by := named(film)
	var p: AnimationPlayer = film.find_children("*", "AnimationPlayer", true, false)[0]
	var model := film.find_child("Model", true, false) as Node3D
	var far := 0.0
	var turn := 0.0
	var seen := 0
	p.pause()
	for f in c.places:
		p.seek((float(f) - 1) / 25.0, true)
		for nm in c.places[f]:
			if not by.has(key(nm)):
				continue
			var m: Array = c.places[f][nm]
			var t: Transform3D = model.global_transform.affine_inverse() * by[key(nm)].global_transform
			var want := Transform3D(Basis(Vector3(m[0], m[4], m[8]), Vector3(m[1], m[5], m[9]), Vector3(m[2], m[6], m[10])), Vector3(m[3], m[7], m[11]))
			seen += 1
			far = maxf(far, t.origin.distance_to(want.origin) * 1000)
			turn = maxf(turn, rad_to_deg((t.basis.orthonormalized().inverse() * want.basis.orthonormalized()).get_rotation_quaternion().get_angle()))
	print("CHECK film: %d places, largest distance %.3f mm, turn %.4f deg, %.2f s long" % [seen, far, turn, p.get_animation("Film").length])
	for f in ["crane_packed.glb", "hoses.glb", "hoses_packed.glb"]:
		var g := glb(f)
		print("CHECK read ", f, ": ", g.find_children("*", "MeshInstance3D", true, false).size(), " meshes")
	print("CHECK hall joints: ", hall_joints.map(func(e): return [e.id, e.nodes.size()]))

func play() -> void:                                          # the machines played by the program itself: does it do what a player expects?
	RenderingServer.render_loop_enabled = false               # nothing to see here (run with --fixed-fps 60; no particles in this game)
	var dt := 1.0 / 120
	var box: RigidBody3D = get_node("pallet0")
	for i in 60:
		await get_tree().physics_frame
	var low := box.global_position
	while fork.global_position.x + 1.60 < box.global_position.x + .30:
		go("fork", .25, 0, dt)
		await get_tree().physics_frame
	for i in 60:
		go("fork", 0, 0, dt)
		await get_tree().physics_frame
	print("PLAY forks in: the pallet moved %.0f mm" % (box.global_position.distance_to(low) * 1000))
	while fork.value.lift < 1.2:
		hand("lift", 1, dt)
		await get_tree().physics_frame
	while fork.value.tilt < 5:
		hand("tilt", 1, dt)
		await get_tree().physics_frame
	var here := fork.global_position
	for i in 420:
		go("fork", -.5, .5 if i > 120 else 0.0, dt)
		await get_tree().physics_frame
	for i in 60:
		go("fork", 0, 0, dt)
		await get_tree().physics_frame
	var on := fork.n["forks"].global_transform.affine_inverse() * box.global_position as Vector3
	print("PLAY lifted 1.2 m, mast back 5 deg, driven back in a bend for %.1f m: the pallet is %.2f m up, on the forks at %s" % [here.distance_to(fork.global_position), box.global_position.y - low.y, on])
	# against a shut door, then through the open one
	drive.fork.merge({"x": map.hall[0] - 22.0, "y": map.hall[1] - 4.75, "a": 0.0, "v": 0.0, "s": 0.0}, true)
	fork.value.lift = .3
	fork.value.tilt = 0
	fork.pose()
	for i in 480:
		go("fork", .6, 0, dt)
		await get_tree().physics_frame
	print("PLAY shut door: stopped with the front axle %.2f m from the wall" % (map.hall[0] - 18.0 - fork.global_position.x))
	who = "fork"
	open_doors()
	for i in 700:
		await get_tree().physics_frame
	for i in 360:
		go("fork", .6, 0, dt)
		await get_tree().physics_frame
	print("PLAY open door: now %.2f m inside; doors " % (fork.global_position.x - (map.hall[0] - 18.0)), hall_joints.map(func(e): return snappedf(e.v, .01)))
	# on foot
	for way in ["shut", "open"]:
		who = "foot"
		walker.global_position = hall.global_position + Vector3(-2, .3, -10.8)
		yaw = -PI / 2
		if way == "open":
			open_doors()
			for i in 200:
				await get_tree().physics_frame
		for i in 360:
			walk(1, 0, dt)
			await get_tree().physics_frame
		print("PLAY on foot, door %s: %.2f m past the wall, feet %.2f m over the floor" % [way, walker.global_position.x - hall.global_position.x, walker.global_position.y - hall.global_position.y])
	# the truck: a bend, then backwards
	var L: Array = longest().points
	var p: Array = L[8]
	var q: Array = L[9]
	var a := atan2(q[1] - p[1], q[0] - p[0])
	drive.truck.merge({"x": p[0], "y": p[1], "a": a, "t": a, "v": 0.0, "s": 0.0}, true)
	var fold := 0.0
	var gap := 0.0
	for i in 1500:
		go("truck", .3, 1.0 if i > 600 else 0.0, dt)
		var pin := trailer.global_transform * Vector3(6.32, 1.15, 0)
		gap = maxf(gap, pin.distance_to(truck.global_transform * v3(tinfo.truck.couplings.fifth_wheel)) * 1000)
		fold = maxf(fold, rad_to_deg(absf(angle_difference(drive.truck.t, drive.truck.a))))
		if i % 8 == 0:
			await get_tree().physics_frame
	print("PLAY truck in a bend: folded %.0f deg, king pin %.3f mm off its place" % [fold, gap])
	drive.truck.merge({"x": p[0], "y": p[1], "a": a, "t": a, "v": 0.0, "s": 0.0}, true)
	var s0 := truck.global_position
	for i in 600:
		go("truck", -.4, .12, dt)
	print("PLAY truck backwards %.1f m with the wheel turned a little: folded %.0f deg" % [s0.distance_to(truck.global_position), rad_to_deg(absf(angle_difference(drive.truck.t, drive.truck.a)))])
	RenderingServer.render_loop_enabled = true

func snap(folder: String, nm: String, eye: Vector3, to: Vector3, fov := 55.0) -> void:
	cam.fov = fov
	cam.look_at_from_position(eye, to)
	for i in 3:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(folder + "/" + nm + ".png")
	print("SHOT %s  draw calls %d  triangles %d" % [nm, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])

func shots(folder: String) -> void:
	hud.visible = false
	var only: String = opt.get("only", "")
	var o := Vector3.ZERO
	if hall:
		o = hall.global_position
		fork.value.lift = 1.3
		fork.value.tilt = 4.0
		fork.pose()
		for e in hall_joints:
			if e.id == "Roller door o1":
				e.want = e.hi
			if e.id.ends_with("o3"):
				e.want = 1.2
			if e.id.ends_with("bridge"):
				e.v = 6.0
			if e.id.ends_with("hoist"):
				e.v = 1.6
		for i in 560:
			if i % 4 == 0:
				await get_tree().physics_frame
			for e in hall_joints:
				if "door" in e.id:
					e.v = move_toward(e.v, e.want, .02)
	var fp := fork.global_position
	var tp := truck.global_position
	var far: float = map.rect[2]
	var L: Array = longest().points
	var a := L[L.size() / 3] as Array
	var b := L[L.size() / 3 + 12] as Array
	var rows := [["yard", o + Vector3(-19, 5, 6), o + Vector3(0, 2.5, -9)], ["forklift", fp + Vector3(3.6, 1.7, 3.4), fp + Vector3(.2, 1.3, 0)], ["two_metres", fp + Vector3(.6, 1.6, 2.6), fp + Vector3(-.3, 1.1, 0)],
		["inside", o + Vector3(33, 2.6, -3.5), o + Vector3(4, 2.4, -12)], ["truck", tp + Vector3(-8, 3.2, -6), tp + Vector3(1, 1.8, 4)], ["street", Vector3(a[0], high(a[0], a[1]) + 2.2, -a[1]), Vector3(b[0], high(b[0], b[1]) + 1.5, -b[1])],
		["map", Vector3(-far * .75, 170, far * .75), Vector3(0, -20, 0)], ["film", (film.global_position if film else o) + Vector3(3, 4, 9), (film.global_position if film else o) + Vector3(2.5, 2.2, -1.5)]]
	for r in rows:
		if only == "" or r[0] in only.split(","):
			await snap(folder, r[0], r[1], r[2])

func measure() -> void:                                       # the same way through the map with 20, 160, 640 trucks; the result beside the program
	var secs := float(opt.get("measure", "4")) if float(opt.get("measure", "4")) > 0 else 4.0
	var L: Array = longest().points
	var out := "Fresing game trial (study 0911)\nmap: %s   card: %s   driver: %s   window: %s\nloading: %s\n\n" % [opt.map, RenderingServer.get_video_adapter_name(), OS.get_video_adapter_driver_info(), get_window().size, JSON.stringify(times)]
	out += "view | trucks | pictures/s | slowest 1 in 100 (ms) | card (ms) | draw calls | million triangles\n"
	for tr in [20, 160, 640]:
		set_traffic(tr)
		for view in ["street", "from the air"]:
			var ms := []
			var gpu := 0.0
			var dc := 0.0
			var pr := 0.0
			var t := 0.0
			while t < secs + .5:
				var s := (t / secs * .5 + .2) * (L.size() - 1) * 4.0
				var a := on_line(L, s, 0)
				var b := on_line(L, s + 25, 0)
				var h := 2.3 if view == "street" else 90.0
				cam.look_at_from_position(Vector3(a.x, high(a.x, a.y) + h, -a.y), Vector3(b.x, high(b.x, b.y) + (1.8 if h < 5 else 40.0), -b.y))
				hud.text = "Measuring - do not touch anything (%s, %d trucks)" % [view, tr]
				var t1 := Time.get_ticks_usec()
				await get_tree().process_frame
				var d := (Time.get_ticks_usec() - t1) / 1000.0
				t += d / 1000.0
				if t > .5:
					ms.append(d)
					gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
					dc += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
					pr += Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
			ms.sort()
			var n: float = maxi(ms.size(), 1)
			out += "%s | %d | %.0f | %.1f | %.1f | %.0f | %.2f\n" % [view, tr, n / maxf(t - .5, .001), ms[int((n - 1) * .99)] if ms.size() else 0.0, gpu / n, dc / n, pr / n / 1e6]
	var path := OS.get_executable_path().get_base_dir() + "/result_%s.txt" % opt.map
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f:
		f.store_string(out)
		f.close()
	print(out)
	hud.text = out + "\nWritten to %s\nEsc = close" % path
	set_traffic(20)
	busy = false
	set_process(false)
	if opt.has("quit"):
		get_tree().quit()
