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
const RIDES := [["truck", ["truck_square", "curtain"], "TRUCK WITH CURTAIN TRAILER"], ["site", ["truck_site", "tipper"], "SITE TRUCK WITH TIPPER"], ["low", ["truck_electric", "low_loader"], "ELECTRIC TRUCK WITH LOW LOADER"],
	["bus", ["bus"], "BUS"], ["van", ["van"], "VAN"]]
var rides := {}                  # id -> Ride
var humps := []                  # [x, y, heading, kind]
var garage: Garage
var feel: PhysicsRayQueryParameters3D
var words := ""
var sea: Sea
var levels_on := true
var hall: Node3D
var hall_model: Node3D
var hall_joints := []            # {id, kind, axis, origin, limits, v, want, nodes: [[node, rest]]}
var film: Node3D
var walker: CharacterBody3D
var who := "fork"
var yaw := 0.0
var pitch := -0.25
var dist := 1.0
var drive := {"fork": {"v": 0.0, "s": 0.0, "x": 0.0, "y": 0.0, "a": 0.0}}
var lines := []
var traffic := {}                # vehicle -> [MultiMesh in full, distant, far]
var cars := []                   # [line, place, direction, speed, which, colour]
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
	if opt.map == "sea":
		await sail(t0)
		return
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
	step("road vehicles", make_rides)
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
	who = opt.get("who", "fork" if map.has("hall") else "truck")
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
	busy = opt.has("check") or opt.has("measure") or opt.has("shots") or opt.has("play") or opt.has("ride") or opt.has("inspect")
	for i in 3:
		await get_tree().physics_frame
	step("humps in the road", make_humps)                          # (now the roads can be felt)
	place_all()
	if opt.has("check"):
		check()
	if opt.has("shots"):
		await shots(opt.shots)
	if opt.has("measure"):
		await measure()
	if opt.has("play"):
		await play()
	if opt.has("inspect"):
		await inspect(opt.inspect)
		get_tree().quit()
	if opt.has("kit"):
		kit_check()
		get_tree().quit()
		return
	if opt.has("garage"):
		await garage_shots(opt.garage)
		get_tree().quit()
		return
	if opt.has("jump"):
		await jump_shots(opt.jump)
		get_tree().quit()
		return
	if opt.has("traffic"):
		traffic_check()
		get_tree().quit()
		return
	if opt.has("ride"):
		ride_check()
	if opt.has("peek"):
		await peek()
	if opt.has("keys"):
		await keys_check()
	if opt.has("check") or opt.has("shots") or opt.has("play") or opt.has("ride"):
		get_tree().quit()

func sail(t0: int) -> void:                                   # the sea instead of a map
	step("sky and light", light)
	env.fog_density = .00012
	cam = Camera3D.new()
	cam.fov = 55
	cam.near = .15
	cam.far = 9000
	add_child(cam)
	cam.make_current()
	cam.position = Vector3(0, 8, 0)
	var layer := CanvasLayer.new()
	hud = Label.new()
	hud.position = Vector2(18, 12)
	hud.add_theme_font_size_override("font_size", 19)
	hud.add_theme_color_override("font_outline_color", Color(0, 0, 0, .8))
	hud.add_theme_constant_override("outline_size", 6)
	layer.add_child(hud)
	add_child(layer)
	busy = opt.has("check") or opt.has("measure") or opt.has("shots") or opt.has("play")
	var s := Sea.new()
	add_child(s)
	step("sea and boats", s.setup.bind(self))
	sea = s
	times["all"] = (Time.get_ticks_msec() - t0) / 1000.0
	print("LOADED ", JSON.stringify(times))
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	if opt.has("check") or opt.has("play"):
		sea_check()
	if opt.has("shots"):
		await sea_shots(opt.shots)
	if opt.has("peek"):
		await peek()
	if opt.has("keys"):
		await keys_check()
	if opt.has("measure"):
		await sea_measure()
	if opt.has("check") or opt.has("shots") or opt.has("play"):
		get_tree().quit()

func step(what: String, f: Callable) -> void:
	var t := Time.get_ticks_msec()
	f.call()
	times[what] = (Time.get_ticks_msec() - t) / 1000.0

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
			if f != "water":
				solid(m, 2 if f == "houses" else 32)              # (32: only wheels feel it - the road's crown, its kerbs, the pavement)

func solid(m: MeshInstance3D, layer := 2) -> void:                         # its own triangles as what one bumps into
	var s := m.mesh.create_trimesh_shape()
	if s == null:
		return
	var b := StaticBody3D.new()
	var c := CollisionShape3D.new()
	c.shape = s
	b.add_child(c)
	b.collision_layer = layer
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
		var k := Vector3i(floori(P[o] / 64.0), floori(P[o + 1] / 64.0), int(P[o + 5]))
		if not by.has(k):
			by[k] = []
		by[k].append(Transform3D(Basis(Vector3.UP, P[o + 3]).scaled(Vector3.ONE * P[o + 4]), Vector3(P[o], P[o + 2], -P[o + 1])))
	for k in by:
		var nm: String = map.plants.shapes[k.z]
		var c := Vector3.ZERO
		for t in by[k]:
			c += t.origin / by[k].size()
		var tree := not nm.begins_with("bush")
		var some: Array = [["_FAR", 0.0, 75.0], ["_MID", 75.0, 170.0], ["_VIEW", 170.0, 0.0]] if tree else [["_FAR", 0.0, 60.0], ["_MID", 60.0, 100.0], ["_VIEW", 100.0, 450.0]]
		if opt.get("levels", "") == "off":                       # as in round 1
			some = [["_FAR", 0.0, 170.0], ["_VIEW", 170.0, 0.0]] if tree else [["_FAR", 0.0, 70.0], ["_VIEW", 70.0, 450.0]]
		for lev in some:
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
			if lev[0] == "_VIEW":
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

func make_rides() -> void:
	for r in RIDES:
		var q := Ride.new()
		q.game = self
		add_child(q)
		for nm in r[1]:
			q.add(nm)
		if r[0] in ["bus", "van"]:
			q.tight = 1.1
			q.fast = 30.0 if r[0] == "van" else 22.0
		rides[r[0]] = q
	garage = Garage.new()
	garage.game = self
	add_child(garage)
	if not garage.ready_with(A):
		garage = null

func road(x: float, y: float) -> float:                        # what a wheel stands on: the road as drawn with its kerbs, else the ground; and the humps
	var h := high(x, y)
	if feel == null:
		feel = PhysicsRayQueryParameters3D.create(Vector3.ZERO, Vector3.ZERO, 32)
	feel.from = Vector3(x, h + 1.0, -y)
	feel.to = Vector3(x, h - .3, -y)
	var q := get_world_3d().direct_space_state.intersect_ray(feel)
	if q:
		h = maxf(h, q.position.y)
	for p in humps:
		var dx: float = x - p[0]
		var dy: float = y - p[1]
		if absf(dx) + absf(dy) < 16:
			h += hump(p[3], dx * cos(p[2]) + dy * sin(p[2]), dy * cos(p[2]) - dx * sin(p[2]))
	return h

func hump(kind: int, along: float, across: float) -> float:
	if absf(across) > 2.6:
		return 0.0
	var edge := clampf((2.6 - absf(across)) / .3, 0, 1)
	if kind == 0:                                                 # one across the road, 9 cm
		return .09 * edge * pow(cos(clampf(along / .95, -1, 1) * PI / 2), 2)
	if kind == 2:                                                 # a crest to fly over: 30 cm high, 12 m long
		return .30 * clampf((2.6 - absf(across)) / .6, 0, 1) * pow(cos(clampf(along / 6.0, -1, 1) * PI / 2), 2)
	if absf(along) > 5.0:                                         # left and right in turn, 6 cm
		return 0.0
	var k := floori((along + 5.0) / 2.0)
	if (k % 2 == 0) != (across > 0):
		return 0.0
	return .06 * edge * clampf(absf(across) / .3, 0, 1) * pow(sin(fposmod(along + 5.0, 2.0) / 2.0 * PI), 2)

func make_humps() -> void:                                     # a strip to try the springs on: 40 m further along the road the truck starts on
	var L: Array = longest().points
	var s0 := near_line(rides.truck.x, rides.truck.y)
	for q in [[45.0, 0], [60.0, 0], [80.0, 1], [112.0, 2], [130.0, 2]]:
		var p := on_line(L, s0 + q[0], 0)
		var f := on_line(L, s0 + q[0] + 1, 0) - p
		humps.append([p.x, p.y, f.angle(), q[1]])
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(.55, .42, .05)
	m.roughness = .9
	for q in humps:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var nu: int = [26, 80, 60][q[3]]
		var lu: float = [1.0, 5.0, 6.1][q[3]]
		for i in nu + 1:
			for j in 27:
				var u := -lu + 2 * lu * i / nu
				var w := -2.6 + 5.2 * j / 26.0
				var px: float = q[0] + cos(q[2]) * u - sin(q[2]) * w
				var py: float = q[1] + sin(q[2]) * u + cos(q[2]) * w
				var h := hump(q[3], u, w)
				st.add_vertex(Vector3(px, road(px, py) + (.008 if h > .002 else -.05), -py))
		for i in nu:
			for j in 26:
				var k_ := i * 27 + j
				for o in [k_, k_ + 1, k_ + 27, k_ + 1, k_ + 28, k_ + 27]:
					st.add_index(o)
		st.generate_normals()
		var mi := MeshInstance3D.new()
		mi.mesh = st.commit()
		mi.material_override = m
		add_child(mi)

func near_line(x: float, y: float) -> float:                   # how far along the longest road a place is
	var L: Array = longest().points
	var best := 1e9
	var at := 0
	for i in L.size():
		var d := Vector2(L[i][0] - x, L[i][1] - y).length()
		if d < best:
			best = d
			at = i
	return at * 4.0

func place_all() -> void:
	var L: Array = longest().points
	var s0 := 40.0
	if map.has("hall"):
		var x: float = map.hall[0] - 18.0
		var y: float = map.hall[1] - 9.5
		drive.fork.merge({"x": x - 6.0, "y": y + 14.25, "a": 0.0}, true)
		for i in 3:
			var q := [Vector2(x - 1.6, y + 14.25), Vector2(x + 9, y + 14.25), Vector2(x + 14, y + 12.0)][i] as Vector2
			get_node("pallet%d" % i).position = Vector3(q.x, map.hall[2] + .06, -q.y)
		walker.position = Vector3(x - 5, map.hall[2] + .3, -(y + 10.35))
		s0 = near_line(x, y) - 30.0
	else:
		var p: Array = L[8]
		var q: Array = L[9]
		var a := atan2(q[1] - p[1], q[0] - p[0])
		drive.fork.merge({"x": p[0] + 9 * cos(a), "y": p[1] + 9 * sin(a), "a": a}, true)
		walker.position = Vector3(p[0], high(p[0], p[1]) + 1, -p[1] - 4)
		for i in 3:
			get_node("pallet%d" % i).position = Vector3(p[0] + 14 * cos(a) + i * 2, high(p[0], p[1]) + .5, -(p[1] + 14 * sin(a)))
	var half: float = longest().half
	var at := s0
	for r in RIDES:                                              # the first on its lane, the others behind it with two wheels on the pavement, so that the traffic gets by
		var q: Ride = rides[r[0]]
		for i in 60:
			var side := maxf(half + .75, 4.4)
			var p := on_line(L, at, side)
			var f := on_line(L, at + 1, side) - p
			q.put(p.x, p.y, f.angle())
			if i > 50 or (at > 30 and not bumps_into(q) and not in_the_way(q)):
				break
			at -= 3.0
		at -= q.cars[0].long + (13.5 if q.cars.size() > 1 else 1.0)
	drive.fork.v = 0.0
	seat("fork")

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
		h.append(road(q.x, q.y))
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
	fork.global_transform = stand(d.x, d.y, d.a, 0.0, -2.03, .59)

func hits(rows: Array) -> bool:                               # boxes over the machine against walls, doors, houses
	var sp := get_world_3d().direct_space_state
	for r in rows:
		var q := PhysicsShapeQueryParameters3D.new()
		q.shape = BoxShape3D.new()
		q.shape.size = r[1]
		q.transform = r[0].global_transform * Transform3D(Basis(), r[2])
		q.collision_mask = 2
		if sp.intersect_shape(q, 1).size():
			return true
	return false

func bumps_into(r: Ride) -> bool:
	var rows := []
	for c in r.cars:
		var z: Dictionary = c.d.size
		var h: float = minf(z.height, 3.2) - .8
		rows.append([c.root, Vector3(z.front - z.rear, h, z.width - .1), Vector3((z.front + z.rear) / 2, .8 + h / 2, 0)])
	if hits(rows):
		return true
	var f := Vector2(cos(r.a), sin(r.a)) * (1 if r.v >= 0 else -1)      # other traffic: only what one drives into, so nobody gets stuck
	for c in cars:
		var o: Vector3 = c.T.origin
		if absf(o.x - r.x) + absf(o.z + r.y) > 60:
			continue
		for e in [r.cars[0].d.size.front if r.v >= 0 else r.cars[-1].d.size.rear]:
			var car: Ride.Car = r.cars[0] if r.v >= 0 else r.cars[-1]
			var g := Vector2(cos(car.a), sin(car.a))
			for side in [-1.0, 0.0, 1.0]:
				var p: Vector2 = car.at + g * e + Vector2(-g.y, g.x) * side * car.d.size.width * .45
				var q: Vector3 = c.T.affine_inverse() * Vector3(p.x, o.y, -p.y)
				if q.x < c.front and q.x > -c.long and absf(q.z) < 1.3:
					return true
	return false

func go(k: String, gas: float, turn: float, dt: float) -> void:
	if k != "fork":
		rides[k].go(gas, turn, dt)
		return
	var d: Dictionary = drive[k]
	var acc := 2.5
	if gas * d.v < 0:
		acc *= 3
	d.v = move_toward(d.v, gas * 5.0, (acc if gas else acc * 1.2) * dt)
	d.s = move_toward(d.s, turn * deg_to_rad(68.0), 1.6 * dt)
	var was := d.duplicate()
	var ds: float = d.v * dt
	d.a += ds * tan(d.s) / 2.03                                 # the rear wheels steer: the front axle's middle rolls
	d.x += cos(d.a) * ds
	d.y += sin(d.a) * ds
	seat(k)
	if ds != 0 and hits([[fork, Vector3(3.0, 1.5, 1.2), Vector3(-1.0, 1.15, 0)]]):
		d.merge(was, true)
		d.v = 0.0
		seat(k)
		ds = 0
	spin[k] = spin.get(k, 0.0) + ds
	for w in fork.info.wheels:
		fork.n[w.node].basis = Basis(Vector3.UP, d.s * w.get("steer", 0.0)) * Basis(Vector3.BACK, -spin.get(k, 0.0) / w.r)

# --- traffic: every vehicle in three levels (full, its outline from 90 m, a block from 260 m), one draw a level, its own colour each ---

var mix := [[["truck_square", "curtain"], 3], [["truck_site", "tipper"], 2], [["truck_electric", "curtain"], 2], [["van"], 3], [["bus"], 1]]

var code: Shader

func make_traffic() -> void:
	for l in js(opt.map + "/lines.json"):
		if l.points.size() > 14:
			lines.append(l)
	code = Shader.new()
	code.code = "shader_type spatial; uniform sampler2D pic : source_color, filter_nearest; uniform sampler2D orm : filter_nearest; uniform float cell; uniform float rows = 1.0; varying vec3 own; void vertex() { own = COLOR.rgb; } void fragment() { ALBEDO = texture(pic, UV).rgb; if (abs(UV.x - cell) < .003 && UV.y < rows) ALBEDO *= own; vec3 o = texture(orm, UV).rgb; ROUGHNESS = o.g; METALLIC = o.b; }"
	for nm in ["truck_square", "truck_site", "truck_electric", "curtain", "tipper", "van", "bus"]:
		var r := glb(nm + "_traffic.glb")
		var by := named(r)
		var info: Dictionary = js(nm + ".json")
		traffic[nm] = {"info": info, "mm": []}
		for lv in ["whole", "distant", "far"]:
			var mesh: Mesh = by[lv].mesh
			var old: BaseMaterial3D = mesh.surface_get_material(0)
			add_level(nm, mesh, old.albedo_texture, old.roughness_texture, info.body_u, 1.0, lv != "whole")
		r.free()
	set_traffic(int(opt.get("trucks", "20")))

func add_level(nm: String, mesh: Mesh, pic: Texture2D, orm: Texture2D, cell: float, rows: float, dark: bool) -> void:
	var m := ShaderMaterial.new()
	m.shader = code
	m.set_shader_parameter("pic", pic)
	m.set_shader_parameter("orm", orm)
	m.set_shader_parameter("cell", cell)
	m.set_shader_parameter("rows", rows)
	mesh.surface_set_material(0, m)
	if dark and mesh.get_surface_count() > 1:
		mesh.surface_set_material(1, load_glass())
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = MultiMesh.new()
	mi.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	mi.multimesh.use_colors = true
	mi.multimesh.mesh = mesh
	mi.custom_aabb = AABB(Vector3(-2000, -200, -2000), Vector3(4000, 400, 4000))
	add_child(mi)
	traffic[nm].mm.append(mi.multimesh)
	traffic[nm].get_or_add("nodes", []).append(mi)

func random_traffic() -> void:                                 # other vehicles for the same number of places on the road
	var had := cars.size()
	for nm in traffic.keys():
		if nm.begins_with("own"):
			for x in traffic[nm].nodes:
				x.queue_free()
			traffic.erase(nm)
	mix = [[["van"], 3], [["bus"], 1]]
	var i := 0
	for one in garage.fleet(12):
		var names := []
		for q in one:
			var nm := "own%d" % i
			i += 1
			traffic[nm] = {"info": q[0], "mm": []}
			for lv in 3:
				add_level(nm, q[1][lv], q[2].albedo_texture, garage.kit.orm, -1.0, 1.0, lv > 0)      # (each kind has its own colours)
			names.append(nm)
		mix.append([names, 1])
	set_traffic(had)

func load_glass() -> Material:                                 # from far away a pane is dark, not see-through
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(.03, .04, .045)
	m.roughness = .08
	return m

var lanes := {}                  # [line, direction] -> {p: places 2 m apart, len}
var joins := {}                  # [line, direction] -> where one may go on at its end: [line, direction, place]
const EACH := 2.0

func lane(j: int, way: int) -> Dictionary:
	var key_ := j * 2 + (1 if way > 0 else 0)
	if not lanes.has(key_):
		var L: Array = lines[j].points
		var end := (L.size() - 1) * 4.0
		var p := PackedVector2Array()
		for i in int(end / EACH):
			var s: float = i * EACH if way > 0 else end - i * EACH
			p.append(on_line(L, s, 1.55 * way))
		lanes[key_] = {"p": p, "len": (p.size() - 1) * EACH, "each": EACH}
	return lanes[key_]

func ways_on(j: int, way: int) -> Array:                        # the roads that begin, end or pass where this one ends
	var key_ := j * 2 + (1 if way > 0 else 0)
	if not joins.has(key_):
		var out := []
		var e: Array = lines[j].points[-1 if way > 0 else 0]
		for k_ in lines.size():
			var L: Array = lines[k_].points
			var best := 1e9
			var at := 0
			for i in L.size():
				if k_ == j and absi(i - (L.size() - 1 if way > 0 else 0)) < 12:
					continue
				var d := Vector2(L[i][0] - e[0], L[i][1] - e[1]).length()
				if d < best:
					best = d
					at = i
			if best < 16:
				for w in [1, -1]:
					var s: float = at * 4.0 if w > 0 else (L.size() - 1 - at) * 4.0
					if (L.size() - 1) * 4.0 - s > 60:
						out.append([k_, w, s])
		var P: PackedVector2Array = lane(j, way).p
		var f := (P[-1] - P[-2]).normalized()
		var good := out.filter(func(o):                                # not back the way one came, when there is another way
			var Q: PackedVector2Array = lane(o[0], o[1]).p
			var i := mini(int((o[2] + 9.0) / EACH), Q.size() - 3)
			return f.dot((Q[i + 1] - Q[i]).normalized()) > -.5 and f.dot(Q[i] - P[-1]) > 1.0)
		joins[key_] = good if good else out
	return joins[key_]

func curve(a: Vector2, fa: Vector2, b: Vector2, fb: Vector2) -> Dictionary:   # from one lane into another
	var d := a.distance_to(b) * .9
	var p := PackedVector2Array()
	for i in 25:
		p.append(a.bezier_interpolate(a + fa * d * .5, b - fb * d * .5, b, i / 24.0))
	var long := 0.0
	for i in 24:
		long += p[i].distance_to(p[i + 1])
	var n := maxi(2, roundi(long))
	var each := long / n
	var out := PackedVector2Array([a])
	var gone := 0.0
	for i in 24:
		var l := p[i].distance_to(p[i + 1])
		while out.size() < n and out.size() * each <= gone + l:
			out.append(p[i].lerp(p[i + 1], (out.size() * each - gone) / l))
		gone += l
	out.append(b)
	return {"p": out, "len": long, "each": each}

func on_way(c: Dictionary, s: float) -> Vector2:                 # a place on the way of a car, also behind it on the road it came from
	var i: int = c.way.size() - 1
	while s < 0 and i > 0:
		i -= 1
		s += c.way[i].len
	var w: Dictionary = c.way[i]
	var q := clampf(s / w.each, -40, w.p.size() - 1.001)
	var k_ := clampi(int(q), 0, w.p.size() - 2)
	return w.p[k_].lerp(w.p[k_ + 1], q - k_)

func go_on(c: Dictionary) -> void:                              # the end of a road: into another one, or - at the map's edge - in again somewhere else
	var w: Dictionary = c.way[-1]
	if c.has("next"):
		c.way.append(lane(c.next[0], c.next[1]))
		c.line = c.next[0] * 2 + (1 if c.next[1] > 0 else 0)
		c.s = c.next[2] + (c.s - w.len)
		if c.next[2] > 0:                                             # what lies behind it is the curve, not the part of this road before it
			var L: Dictionary = c.way[-1]
			var i := int(c.next[2] / EACH)
			c.way[-1] = {"p": L.p.slice(i), "len": L.len - i * EACH, "each": EACH}
			c.from = i * EACH
			c.s -= i * EACH
		c.erase("next")
	else:
		var j: int = c.line / 2
		var way := 1 if c.line % 2 else -1
		var o := ways_on(j, way)
		if o.is_empty():
			var many := []
			for i in lines.size():
				for q in [1, -1]:
					var e: Array = lines[i].points[0 if q > 0 else -1]
					if ways_on(i, -q).is_empty() and Vector2(e[0] - cam.position.x, e[1] + cam.position.z).length() > 60:
						many.append([i, q])
			for t in 12:
				var n: Array = many.pick_random() if many else [j, way]
				if t == 11 or not taken(n[0] * 2 + (1 if n[1] > 0 else 0), 24.0, c):
					c.way = [lane(n[0], n[1])]
					c.line = n[0] * 2 + (1 if n[1] > 0 else 0)
					break
			c.from = 0.0
			c.s = 24.0
		else:
			var n: Array = o.pick_random()
			var to: Dictionary = lane(n[0], n[1])
			var i := mini(int((n[2] + 9.0) / EACH), to.p.size() - 3)
			var p: PackedVector2Array = w.p
			c.way.append(curve(p[-1], (p[-1] - p[-2]).normalized(), to.p[i], (to.p[i + 1] - to.p[i]).normalized()))
			c.next = [n[0], n[1], i * EACH]
			c.line = -1
			c.s -= w.len
	while c.way.size() > 4:
		c.way.pop_front()

func in_the_way(q: Ride) -> bool:                                # stands on another road or its corner?
	for c in q.cars:
		var f := Vector2(cos(c.a), sin(c.a))
		for i in 4:
			var p: Vector2 = c.at + f * lerpf(c.d.size.front, c.d.size.rear, i / 3.0)
			for l in lines:
				if l.points == longest().points:
					continue
				for e in l.points:
					if absf(e[0] - p.x) + absf(e[1] - p.y) < 9.0:
						return true
	return false

var ball: PhysicsShapeQueryParameters3D

func clear_view(mid: Vector3, eye: Vector3) -> Vector3:          # never inside a house or behind a wall: first from higher up, then from closer by
	if ball == null:
		ball = PhysicsShapeQueryParameters3D.new()
		ball.shape = SphereShape3D.new()
		ball.shape.radius = .7
		ball.collision_mask = 2
	var way := eye - mid
	var side := way.cross(Vector3.UP).normalized()
	var want := 0.0
	var most := 0.0
	for up in [0.0, .25, .5, .8]:
		if up and way.normalized().y > .9 - up * .5:
			break
		var free := far_as_free(mid, way.rotated(side, up))
		if free > most + .12:
			most = free
			want = up
		if free > .98:
			break
	lift = lerpf(lift, want, 1.0 if shots_only else .06)             # (softly: the view must not jump)
	var w := way.rotated(side, lift)
	return mid + w * maxf(far_as_free(mid, w), .12)

var lift := 0.0
var shots_only := false

func far_as_free(mid: Vector3, w: Vector3) -> float:
	ball.transform = Transform3D(Basis(), mid)
	ball.motion = w
	return get_world_3d().direct_space_state.cast_motion(ball)[0]

func taken(line: int, at: float, me: Dictionary) -> bool:        # is there another one at this place of that road?
	for c in cars:
		if c.line == line and c != me and absf(c.from + c.s - at) < 22:
			return true
	return false

func set_traffic(k: int) -> void:
	seed(5)
	cars.clear()
	var long := 0.0
	for l in lines:
		long += l.points.size()
	var bag := []
	for q in mix:
		for i in q[1]:
			bag.append(q[0])
	for i in k:
		var j := 0
		var way := 1
		var at := 0.0
		for t in 12:                                                  # a place where nobody is yet
			var p := randf() * long
			j = 0
			while p > lines[j].points.size():
				p -= lines[j].points.size()
				j += 1
			way = 1 if randf() < .5 else -1
			at = clampf(p * 4.0, 24, (lines[j].points.size() - 2) * 4.0)
			var o := Vector2.ZERO
			if not taken(j * 2 + (1 if way > 0 else 0), at, {}):
				var free := true
				o = on_line(lines[j].points, at if way > 0 else (lines[j].points.size() - 1) * 4.0 - at, 1.55 * way)
				for r in rides:
					if rides[r].cars and rides[r].cars[0].at.distance_to(o) < 26:
						free = false
				if free:
					break
		var kind: Array = bag[i % bag.size()]
		var info: Dictionary = traffic[kind[0]].info
		var c := {"way": [lane(j, way)], "line": j * 2 + (1 if way > 0 else 0), "from": 0.0, "s": at, "fast": randf_range(7, 14), "kind": kind,
			"c0": Color.from_hsv(randf(), randf_range(.2, .85), randf_range(.25, .8)).srgb_to_linear(), "c1": Color.from_hsv(randf(), randf_range(.0, .5), randf_range(.5, .9)).srgb_to_linear(), "gap": 99.0, "wait": 0.0, "T": Transform3D(), "seen": 99.0}
		c.v = c.fast
		c.long = -info.size.rear if kind.size() == 1 else 14.5
		c.front = info.size.front
		cars.append(c)
	for nm in traffic:
		for m in traffic[nm].mm:
			m.instance_count = k * 2
			m.visible_instance_count = 0
	move_traffic(0)

func on_line(l: Array, s: float, side: float) -> Vector2:
	var k := clampf(s / 4.0, 0, l.size() - 1.001)
	var i := int(k)
	var a := Vector2(l[i][0], l[i][1])
	var b := Vector2(l[i + 1][0], l[i + 1][1])
	var f := (b - a).normalized()
	return a.lerp(b, k - i) + Vector2(f.y, -f.x) * side

var turn_ := 0
var squares := {}

func gaps() -> void:                                            # how much free road everyone has ahead: the one in front on the same road, and the machines you drive
	turn_ += 1
	if turn_ % 6 == 1:
		var by := {}
		for c in cars:
			if c.line >= 0:
				by.get_or_add(c.line, []).append([c.from + c.s, c])
			c.gap = 99.0
		for q in by:
			var L: Array = by[q]
			L.sort_custom(func(a, b): return a[0] < b[0])
			for i in L.size() - 1:
				L[i][1].gap = L[i + 1][0] - L[i + 1][1].long - L[i][0] - L[i][1].front - 3.0
	var spots := []
	for r in rides:
		for c in rides[r].cars:
			var f := Vector2(cos(c.a), sin(c.a))
			for i in 4:
				spots.append(c.at + f * lerpf(c.d.size.front, c.d.size.rear, i / 3.0))
	spots.append(Vector2(drive.fork.x, drive.fork.y))
	spots.append(Vector2(walker.position.x, -walker.position.z))
	if turn_ % 6 == 1:                                             # who is where, in squares of 12 m
		squares.clear()
		for c in cars:
			for d in [0.0, .33, .67, 1.0]:
				var p := on_way(c, c.s + lerpf(c.front, -c.long, d))
				squares.get_or_add(Vector2i((p / 12.0).floor()), []).append([p, c])
	for i in range(turn_ % 6, cars.size(), 6):
		var c: Dictionary = cars[i]
		var at := on_way(c, c.s)
		c.cross = 99.0
		c.wait = (c.wait + .1 if c.v < .3 else 0.0) if c.wait >= 0 else c.wait + .1
		if c.wait > 6.0:                                              # two wait for each other: one goes
			c.wait = -4.0
		if c.wait >= 0:
			for d in range(1, 22, 3):
				var q := on_way(c, c.s + c.front + d)
				for e in squares.get(Vector2i((q / 12.0).floor()), []):
					if e[1] != c and (e[1].line != c.line or c.line < 0) and e[0].distance_squared_to(q) < 3.2 and d < c.cross:
						var fa := on_way(c, c.s + 1) - on_way(c, c.s)
						var fb := on_way(e[1], e[1].s + 1) - on_way(e[1], e[1].s)
						if fa.dot(fb) > -.7 * fa.length() * fb.length():     # (who comes towards one passes on the other lane)
							c.cross = float(d) - 1.0
				if c.cross < 99:
					break
		var near := false
		for p in spots:
			if absf(p.x - at.x) < 45 and absf(p.y - at.y) < 45:
				near = true
				break
		c.block = 99.0
		if near:
			for d in range(0, 40, 3):                                      # along its own way, bends too
				var q := on_way(c, c.s + c.front + d)
				for p in spots:
					if q.distance_squared_to(p) < 5.0 and d < c.block:
						c.block = float(d) - 2.0
				if c.block < 99:
					break

func move_traffic(dt: float) -> void:
	var many := {}
	for nm in traffic:
		many[nm] = [0, 0, 0]
	var eye := cam.global_position if cam else Vector3.ZERO
	if dt > 0:
		gaps()
	for c in cars:
		var free := minf(minf(c.gap, c.get("block", 99.0)), c.get("cross", 99.0))
		var want: float = c.fast * (.45 if c.line < 0 else 1.0)          # slowly round a corner
		var left: float = c.way[-1].len - c.s
		if c.line >= 0 and left < 40:
			want = minf(want, maxf(c.fast * .45, left * .35))
		want = minf(want, sqrt(maxf(free, 0.0) * 6.0))                  # as fast as it can still stop
		c.v = move_toward(c.v, want, (5.0 if want < c.v else 1.6) * dt)
		c.s += c.v * dt
		if c.gap < 99:
			c.gap -= c.v * dt * .5
		if c.s > c.way[-1].len:
			go_on(c)
		var info: Dictionary = traffic[c.kind[0]].info
		var f := on_way(c, c.s)
		var back: float = -info.axles[-1].x
		var b := on_way(c, c.s - back)
		var near: bool = eye.distance_squared_to(Vector3(f.x, eye.y, -f.y)) < 8100 and dt > 0
		var pf := Vector3(f.x, road(f.x, f.y) if near else high(f.x, f.y) + .035, -f.y)
		var pb := Vector3(b.x, road(b.x, b.y) if near else high(b.x, b.y) + .035, -b.y)
		var X := (pf - pb).normalized()
		var Z := X.cross(Vector3.UP).normalized()
		var T := Transform3D(Basis(X, Z.cross(X), Z), pf)
		c.T = T
		var d := eye.distance_to(pf)
		var lv := 0 if d < 90 or not levels_on else (1 if d < 260 else 2)
		show_one(c.kind[0], lv, many, T, c.c0)
		if c.kind.size() > 1:                                          # the trailer: its king pin on the fifth wheel, its axles on the road
			var ti: Dictionary = traffic[c.kind[1]].info
			var hk := T * v3(info.couplings.fifth_wheel)
			var pin: float = ti.hitch[1][0] - ti.axles[1].x
			var r := on_way(c, c.s + info.couplings.fifth_wheel[0] - pin * .96)      # (it cuts the corner a little)
			var ax := Vector3(r.x, (road(r.x, r.y) if near else high(r.x, r.y) + .035) + ti.hitch[1][2], -r.y)
			X = (hk - ax).normalized()
			Z = X.cross(Vector3.UP).normalized()
			var B := Basis(X, Z.cross(X), Z)
			show_one(c.kind[1], lv, many, Transform3D(B, hk - B * v3(ti.hitch[1])), c.c1)
	for nm in traffic:
		for q in 3:
			traffic[nm].mm[q].visible_instance_count = many[nm][q]

func show_one(nm: String, lv: int, many: Dictionary, T: Transform3D, c: Color) -> void:
	var m: MultiMesh = traffic[nm].mm[lv]
	var i: int = many[nm][lv]
	m.set_instance_transform(i, T)
	m.set_instance_color(i, c)
	many[nm][lv] = i + 1

# --- playing ---

func k(a: int) -> float:
	return 1.0 if Input.is_physical_key_pressed(a) else 0.0

func _physics_process(dt: float) -> void:
	if hud == null:
		return
	if sea:
		return
	if not busy:
		var gas := k(KEY_W) + k(KEY_UP) - k(KEY_S) - k(KEY_DOWN)
		var turn := k(KEY_A) + k(KEY_LEFT) - k(KEY_D) - k(KEY_RIGHT)
		go("fork", clampf(gas, -1, 1) if who == "fork" else 0.0, clampf(turn, -1, 1) if who == "fork" else 0.0, dt)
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
		if sea:
			sea.yaw -= e.relative.x * .003
			sea.pitch = clampf(sea.pitch - e.relative.y * .003, -1.4, .1)
			return
		yaw -= e.relative.x * .003
		pitch = clampf(pitch - e.relative.y * .003, -1.4, 1.2 if who == "foot" else .1)
	elif e is InputEventMouseButton and e.pressed:
		var near: Array = [self] if sea == null else [sea]
		if e.button_index == MOUSE_BUTTON_LEFT:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		elif e.button_index == MOUSE_BUTTON_WHEEL_UP:
			near[0].dist = maxf(.25, near[0].dist * .9)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			near[0].dist = minf(6, near[0].dist * 1.1)
	elif e is InputEventKey and e.pressed and not e.echo:
		if sea and e.physical_keycode != KEY_ESCAPE:
			sea.key(e)
			return
		if e.physical_keycode >= KEY_1 and e.physical_keycode <= KEY_9 and rides.has(who):
			rides[who].toggle(e.physical_keycode - KEY_1)
			return
		match e.physical_keycode:
			KEY_TAB:
				var all: Array = ["fork"] + rides.keys() + ["foot"]
				who = all[(all.find(who) + 1) % all.size()]
				words = ""
				yaw = 0.0
				pitch = -.25 if who != "foot" else 0.0
			KEY_SPACE:
				open_doors()
			KEY_C:
				if rides.has(who):
					words = rides[who].couple()
			KEY_B:
				if garage and garage.shown():
					garage.hide_it()
				elif garage:
					garage.show_for(who)
			KEY_N:
				if garage:
					garage.random(who)
			KEY_M:
				if garage:
					random_traffic()
			KEY_V:
				levels_on = not levels_on
			KEY_T:
				set_traffic(20 if cars.size() >= 1280 else cars.size() * 2)
			KEY_BACKSPACE:
				place_all()
			KEY_ESCAPE:
				if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
					Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
				else:
					get_tree().quit()

func open_doors() -> void:                                    # the doors near where one is; on foot also the nearest door of a vehicle
	var p: Vector3 = walker.global_position if who == "foot" else (fork.global_position if who == "fork" else rides[who].cars[0].root.global_position)
	if who == "foot":
		var best := 2.6
		var o = null
		for r in rides:
			for q in rides[r].list():
				var n: Node3D = q[0].n[Ride.key(q[1])]
				var away := (n.global_position - p) * Vector3(1, 0, 1)
				if away.length() < best and q[1] != "legs":
					best = away.length()
					o = q[0].open[q[1]]
		if o:
			o[1] = 0.0 if o[1] > .5 else 1.0
			return
	if hall == null:
		return
	for e in hall_joints:
		if "door" in e.id:
			var o: Vector3 = hall.global_transform * v3([e.origin.x, e.origin.y, 1.0])
			if o.distance_to(p) < (9.0 if e.kind == "slide" else 3.0):
				e.want = e.hi if e.want == 0.0 else 0.0

func look() -> void:
	if who == "foot":
		cam.global_transform = Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch), walker.global_position + Vector3(0, 1.65, 0))
		return
	var on := who == "fork"
	var n: Node3D = fork if on else rides[who].cars[0].root
	var long: float = 0.0 if on else rides[who].cars[0].long
	var r := (6.0 if on else (17.0 if rides[who].cars.size() > 1 else 5.0 + long)) * dist
	var mid := n.global_position + n.global_transform.basis.x * (.2 if on else (-5.0 if rides[who].cars.size() > 1 else -long / 3)) + Vector3(0, 1.3 if on else 2.0, 0)
	var a: float = drive.fork.a if on else rides[who].a
	var b := Basis(Vector3.UP, a - PI / 2 + yaw + (.5 if on else .3)) * Basis(Vector3.RIGHT, pitch)
	var eye := mid + b * Vector3(0, 0, r)
	eye = clear_view(mid, eye)
	eye.y = maxf(eye.y, high(eye.x, -eye.z) + .4)
	cam.look_at_from_position(eye, mid)

func _process(dt: float) -> void:
	if hud == null:
		return
	var d := minf(dt, .05)
	if sea:
		if not busy:                                                # boats and vehicles move with every picture, not 60 times a second
			sea.keys(d)
			sea.step(d)
			sea.look()
		sea.send()
		sea.paint.queue_redraw()
	else:
		if not busy:
			var gas := clampf(k(KEY_W) + k(KEY_UP) - k(KEY_S) - k(KEY_DOWN), -1, 1)
			var turn := clampf(k(KEY_A) + k(KEY_LEFT) - k(KEY_D) - k(KEY_RIGHT), -1, 1)
			for v in rides:
				if who == v or rides[v].v != 0.0:
					go(v, gas if who == v else 0.0, turn if who == v else 0.0, d)
				rides[v].moves(d)
		move_traffic(d)
	if busy:
		return
	var card := get_viewport().get_viewport_rid()
	hud.text = "%d pictures/s   %d draw calls   %.2f million triangles   card %.1f ms" % [Engine.get_frames_per_second(), Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.viewport_get_measured_render_time_gpu(card)]
	if sea:
		hud.text += "\n" + sea.hud()
		return
	look()
	hud.text += "   %d vehicles on the road\n" % cars.size()
	if who == "fork":
		hud.text += "FORKLIFT:  W A S D drive   R / F forks up / down   Q / E mast back / forward"
	elif who == "foot":
		hud.text += "ON FOOT:  W A S D walk   Shift faster   mouse looks (click first)   Space opens the door in front of you, a vehicle's too"
	else:
		var r: Ride = rides[who]
		hud.text += "%s:  W A S D drive   %d km/h" % [RIDES[rides.keys().find(who)][2], absf(r.v * 3.6)]
		if garage and garage.own.has(who):
			hud.text += "   B put your own together   N random"
		var some := []
		var L := r.list()
		for i in L.size():
			some.append("%d %s" % [i + 1, L[i][2]])
		hud.text += ("\nOpen and shut:  " + "   ".join(some) if some else "") + ("   C trailer off / on" if r.cars.size() > 1 else "") + ("   " + words if words else "")
	hud.text += "\nTab next machine / on foot   Space doors of the hall near you   J L I K U O overhead crane   T more traffic   M random traffic   V levels %s   Backspace start again   Esc stop" % ("on" if levels_on else "OFF")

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
		if not FileAccess.file_exists(A + "/" + f):                       # (files of round 1's test, not in the zip)
			continue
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
	RenderingServer.render_loop_enabled = true

func P_near_tree() -> Vector3:
	var P := FileAccess.get_file_as_bytes(A + "/" + opt.map + "/plants.f32").to_float32_array()
	for i in range(P.size() / 12, P.size() / 6):
		if String(map.plants.shapes[int(P[i * 6 + 5])]).begins_with("broad"):
			return Vector3(P[i * 6], P[i * 6 + 2], -P[i * 6 + 1])
	return Vector3.ZERO

func along(q: Ride, from: float, fast: float, dt: float) -> void:   # drives by itself along the middle of the longest road, at one speed
	var L: Array = longest().points
	var p := on_line(L, from, 0)
	var f := on_line(L, from + 1, 0) - p
	q.put(p.x, p.y, f.angle())
	q.v = fast
	var keep := q.fast
	q.fast = maxf(fast, 1)
	var to := near_line(humps[-1][0], humps[-1][1])
	for i in 6000:
		var s := near_line(q.x, q.y)
		var aim := on_line(L, s + maxf(14, fast), 0) - Vector2(q.x, q.y)
		q.go(1, clampf(angle_difference(q.a, aim.angle()) * 2.5, -1, 1), dt)
		if s > to + 45 or q.v < 1:
			break
		seen.append([s, q])
		look_at_it(q, dt)
	q.fast = keep

var seen := []
var got := {}

func look_at_it(q: Ride, dt: float) -> void:
	var up := 1e9
	for c in q.cars:
		for w in c.wheels:
			var air: float = w.h - w.g
			if air > got.get("air", 0.0):
				got.air = air
				got.which = "%s wheel at %.1f, %.0f m on" % [c.d.name, w.x, near_line(q.x, q.y) - near_line(humps[0][0], humps[0][1])]
			got.air = maxf(got.get("air", 0.0), air)
			got.under = maxf(got.get("under", 0.0), -air)
			got.travel = maxf(got.get("travel", 0.0), absf(w.h - (c.z + (w.x - c.mid) * c.p + w.y * c.r)))
			up = minf(up, air)
	var c: Ride.Car = q.cars[0]
	if up > .03:
		got.time = got.get("time", 0.0) + dt
		if got.get("was", null) != null:                              # nothing under it: it must fall as anything falls (all its weight together, wheels too)
			var all: float = c.vz
			for w in c.wheels:
				all += w.v * Ride.WHEEL / c.wheels.size()
			if got.get("all", null) != null and q.cars.size() == 1:
				var g: float = (got.all - all) / (1 + Ride.WHEEL) / dt
				got.g0 = minf(got.get("g0", 99.0), g)
				got.g1 = maxf(got.get("g1", 0.0), g)
			got.all = all
		got.was = true
	else:
		got.was = null
		got.all = null
	got.lean = maxf(got.get("lean", 0.0), rad_to_deg(absf(c.r)))
	if q.cars.size() > 1:
		got.pin = maxf(got.get("pin", 0.0), (q.cars[1].root.global_transform * v3(q.cars[1].d.hitch[1])).distance_to(c.root.global_transform * v3(c.d.couplings.fifth_wheel)) * 1000)
	if is_nan(c.z) or absf(c.z - high(q.x, q.y)) > 5:
		got.bad = true

func same_shape(a: Node, b: Node, at := "") -> Array:          # two vehicles node by node: [nodes looked at, largest difference in mm, what differs]
	var out := [0, 0.0, []]
	var A_ := {}
	var B_ := {}
	for q in [[a, A_], [b, B_]]:
		for x in q[0].find_children("*", "MeshInstance3D", true, false):
			if x.mesh:
				var box: AABB = x.mesh.get_aabb()
				var t := Transform3D()
				var y: Node3D = x
				while y != q[0]:
					t = y.transform * t
					y = y.get_parent()
				var n := 0
				for i in x.mesh.get_surface_count():
					n += x.mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX].size() / 3
				q[1][String(x.name)] = [t * box.position, t * box.end, n]
	for k_ in A_:
		if not B_.has(k_):
			out[2].append("no " + k_)
			continue
		out[0] += 1
		out[1] = maxf(out[1], maxf(A_[k_][0].distance_to(B_[k_][0]), A_[k_][1].distance_to(B_[k_][1])) * 1000)
		if A_[k_][2] != B_[k_][2]:
			out[2].append("%s %d / %d" % [k_, A_[k_][2], B_[k_][2]])
	for k_ in B_:
		if not A_.has(k_):
			out[2].append("more " + k_)
	return out

func kit_check() -> void:
	RenderingServer.render_loop_enabled = false
	var kit: Kit = garage.kit
	for q in [["truck_long_square", "truck_square"], ["truck_site", "truck_site"], ["truck_electric", "truck_electric"], ["semi_curtain_long", "curtain"], ["semi_tipper_box", "tipper"], ["semi_low_ramps", "low_loader"]]:
		if kit.designs.has(q[0]):
			var two := kit.build(q[0], kit.usual(q[0]), Color.RED, Color.RED)
			var other := glb(q[1] + "_near.glb")
			print("KIT %s against the app's own: %s" % [q[0], same_shape(named(other)[q[1]], two[1])])
			two[1].free()
			other.free()
	var r := RandomNumberGenerator.new()
	r.seed = 3
	var ms := []
	var bad := []
	for i in 60:
		garage.own.truck = kit.any(r)
		ms.append(garage.put_on("truck"))
		var q: Ride = rides.truck
		for c in q.cars:
			for w in c.wheels:
				if not c.n.has(w.node):
					bad.append([c.d.name, w.node])
			for m in c.d.moves:
				if not c.n.has(Ride.key(m)):
					bad.append([c.d.name, m])
			if not c.root.global_transform.is_finite() or c.wheels.size() < 4:
				bad.append(c.d.name)
		for v in garage.own.truck:
			for n in kit.designs[v[0]].no:
				if Kit.same(v[1][n[0]], n[1]) and Kit.same(v[1][n[2]], n[3]):
					bad.append(["does not go together", v[0], n])
		for k_ in 40:
			q.go(1, .3, 1.0 / 60)
		if q.v < .5 and q.cars[0].holds > 0:
			bad.append("does not drive: " + q.cars[0].d.name)
		if q.cars.size() > 1:
			var off: float = (q.cars[1].root.global_transform * v3(q.cars[1].d.hitch[1])).distance_to(q.cars[0].root.global_transform * v3(q.cars[0].d.couplings.fifth_wheel)) * 1000
			if off > 1:
				bad.append(["king pin", off])
		place_all()
	ms.sort()
	print("KIT 60 vehicles at random: built in %.0f ms, the slowest %.0f ms; faults: %s" % [ms[30], ms[-1], bad.slice(0, 6)])
	var t := Time.get_ticks_msec()
	random_traffic()
	print("KIT random traffic: %d ms" % (Time.get_ticks_msec() - t))
	for nm in traffic:
		if nm.begins_with("own"):
			var some := []
			for m in traffic[nm].mm:
				var n := 0
				for i in m.mesh.get_surface_count():
					n += m.mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX].size() / 3
				some.append(n)
			print("KIT   ", traffic[nm].info.name, " ", some)

func jump_shots(folder: String) -> void:                       # over the crest at 80 km/h, looked at from beside when it is highest
	hud.visible = false
	set_traffic(0)
	set_process(false)
	for r in ["van", "truck", "bus"]:
		for o in rides:
			rides[o].visible = o == r
		var q: Ride = rides[r]
		var best := [0.0]
		for turn in 2:                                                  # once to find the moment, once to stop there
			var p := on_line(longest().points, near_line(humps[0][0], humps[0][1]) - 40, 0)
			var f := on_line(longest().points, near_line(humps[0][0], humps[0][1]) - 39, 0) - p
			q.put(p.x, p.y, f.angle())
			q.v = 80 / 3.6
			for i in 700:
				var s := near_line(q.x, q.y)
				var aim := on_line(longest().points, s + 22, 0) - Vector2(q.x, q.y)
				q.go(1, clampf(angle_difference(q.a, aim.angle()) * 2.5, -1, 1), 1.0 / 60)
				var up := 0.0
				for w in q.cars[0].wheels:
					up += (w.h - w.g) / q.cars[0].wheels.size()
				if turn == 0 and up > best[0]:
					best = [up, i]
				if turn == 1 and i == best[1]:
					break
		q.moves(.01)
		var c: Ride.Car = q.cars[0]
		var B := c.root.global_transform
		var m: float = (c.d.size.front + c.d.size.rear) / 2
		print("JUMP %s: %.2f m over the road on average" % [r, best[0]])
		await snap(folder, "jump_" + r, Vector3(B.origin.x, high(q.x, q.y) + 1.3, B.origin.z) + B.basis.z * (-8.5 if r == "van" else 7.0) + B.basis.x * 5, B * Vector3(m * .6, .5, 0))

func garage_shots(folder: String) -> void:                     # the panel, and nine vehicles drawn at random
	garage.chance.seed = int(opt.get("seed", "7"))
	who = "truck"
	yaw = .5
	garage.show_for("truck")
	look()
	set_process(false)
	await snap_as_is(folder, "panel")
	garage.hide_it()
	hud.visible = false
	set_traffic(0)
	for i in 9:
		garage.random("truck")
		var q: Ride = rides.truck
		var c: Ride.Car = q.cars[0]
		var l: float = c.d.size.front - q.cars[-1].d.size.rear + (0.0 if q.cars.size() < 2 else 3.0)
		var B := c.root.global_transform
		await snap(folder, "random%d" % i, B * Vector3(c.d.size.front + 4.5, 2.6, -7.5 - l * .15), B * Vector3(-l * .22, 1.4, 0))
	random_traffic()
	var i := 0
	for nm in traffic:
		if nm.begins_with("own") and i < 9:
			for lv in 3:
				for m in traffic:
					for x in traffic[m].mm:
						x.visible_instance_count = 0
				var mm: MultiMesh = traffic[nm].mm[lv]
				var h := high(0, 0) + 40
				mm.instance_count = 1
				mm.visible_instance_count = 1
				mm.set_instance_transform(0, Transform3D(Basis(), Vector3(0, h, 0)))
				var z: Dictionary = traffic[nm].info.size
				var l: float = z.front - z.rear
				await snap(folder, "own%d_%d" % [i, lv], Vector3(z.front + l * .35, h + 3, -l * .6 - 2), Vector3((z.front + z.rear) / 2, h + 1.2, 0))
			i += 3

func snap_as_is(folder: String, nm: String) -> void:
	for i in 4:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(folder.path_join(nm + ".png"))

func traffic_check() -> void:                                 # a minute and a half of traffic: does anything jump, turn on the spot, drive through something, or stand still for ever?
	RenderingServer.render_loop_enabled = false                  # (nothing is looked at here)
	var dt := 1.0 / 30
	set_traffic(int(opt.get("trucks", "160")))
	for q in rides:
		rides[q].put(rides[q].x, rides[q].y, rides[q].a)
	var jumps := 0
	var turns := 0
	var again := 0
	var through := 0
	var into := 0
	var gone := 0.0
	var worst := 0.0
	var where := []
	for i in 90 * 30:
		var was := []
		for c in cars:
			was.append([c.T, c.way[0], c.v])
		move_traffic(dt)
		for j in cars.size():
			var c: Dictionary = cars[j]
			var m: float = c.T.origin.distance_to(was[j][0].origin)
			gone += c.v * dt
			var turn := rad_to_deg(c.T.basis.x.angle_to(was[j][0].basis.x))
			if m > 40 or (c.way.size() == 1 and m > 5):
				again += 1                                                 # came in again at another edge of the map
			elif i > 0:
				if m > c.v * dt * 1.6 + .1:
					jumps += 1
				worst = maxf(worst, turn)
				if turn > 12:
					turns += 1
					if where.size() < 4:
						where.append([c.kind[0], c.line, snappedf(c.s, .1), snappedf(turn, 1), snappedf(m, .01)])
		if i % 60 == 30:
			for j in cars.size():
				var a: Dictionary = cars[j]
				var nose: Vector3 = a.T * Vector3(a.front, 1, 0)
				for l in cars.size():
					if l == j:
						continue
					var b: Dictionary = cars[l]
					if absf(b.T.origin.x - nose.x) + absf(b.T.origin.z - nose.z) > 30:
						continue
					var q: Vector3 = b.T.affine_inverse() * nose
					if q.x < b.front - .3 and q.x > -b.long + .5 and absf(q.z) < 1.0:
						through += 1
						if a.v > .2 and where.size() < 8:
							where.append(["in", a.kind[0], a.line, b.line, snappedf(a.v, .1), snappedf(q.x, .1), snappedf(q.z, .1)])
				for r in rides:
					for car in rides[r].cars:
						var q: Vector3 = car.root.global_transform.affine_inverse() * nose
						if q.x < car.d.size.front and q.x > car.d.size.rear and absf(q.z) < 1.2:
							into += 1
	var still := 0
	for c in cars:
		if c.v < .1:
			still += 1
	var why := {}
	for c in cars:
		if c.v < .1:
			var k_: String = "road" if c.gap < 1 else ("machine" if c.get("block", 99.0) < 1 else ("crossing" if c.get("cross", 99.0) < 1 else "other"))
			why[k_] = why.get(k_, 0) + 1
	print("TRAFFIC standing for ", why)
	print("TRAFFIC %d vehicles, 90 s: %.0f m each; %d came in again at another edge; jumps %d; turned more than 12 degrees in one picture %d (most %.1f); nose inside another %d of %d looks; inside a parked machine %d; standing at the end %d; %s" % [cars.size(), gone / cars.size(), again, jumps, turns, worst, through, cars.size() * 45, into, still, where])

func ride_check() -> void:                                    # road vehicles on their springs, and what opens on them
	var dt := 1.0 / 60
	for r in rides:
		if opt.has("only") and not r in opt.only.split(","):       # (so that they can be checked side by side)
			continue
		var q: Ride = rides[r]
		var c: Ride.Car = q.cars[0]
		var s0 := near_line(humps[0][0], humps[0][1]) - 40
		var p := on_line(longest().points, s0, 0)
		var f := on_line(longest().points, s0 + 1, 0) - p
		q.put(p.x, p.y, f.angle())
		var z0: float = c.z
		var most := 0.0
		for i in 180:
			q.go(0, 0, dt)
			most = maxf(most, absf(c.z - z0) * 1000)
		if c.root.global_transform.basis.y.y < .9 or c.root.global_transform.basis.determinant() < .99:
			print("RIDE %s: NOT UPRIGHT" % r)
		print("RIDE %s: standing 3 s moves %.2f mm" % [r, most])
		for kmh in [20, 50, 80]:
			got = {}
			along(q, s0, kmh / 3.6, dt)
			print("RIDE %s at %d km/h: wheels up to %.0f mm over the road (%s), all of them in the air for %.2f s%s; %.0f mm into the tyre; travel %.0f mm; leans %.1f deg; king pin off %.2f mm%s" % [r, kmh, got.air * 1000, got.get("which", ""), got.get("time", 0.0), (" falling at %.2f - %.2f m/s2" % [got.g0, got.g1]) if got.has("g0") else "", got.under * 1000, got.travel * 1000, got.lean, got.get("pin", 0.0), "  BAD" if got.has("bad") else ""])
		# drawn axle beams lean as their wheels stand
		q.put(p.x, p.y, f.angle())
		# brake hard, then a bend (flat numbers: the ground is hilly, so taken against the same drive without springs would be better)
		var line := []
		for k_ in q.list().size():
			if q.list()[k_][1] != "legs":                                  # (legs: the app's "opened" is up, where they are on the road)
				q.toggle(k_)
		for i in 1400:
			q.moves(dt)
		var worst := 0.0
		var seen := 0
		for car in q.cars:
			for e in car.d.get("check", []):
				for i in e.rest.size():
					var at: Vector3 = car.root.global_transform.affine_inverse() * (car.n[Ride.key(e.node)].global_transform * v3(e.rest[i]))
					var d := at.distance_to(v3(e.world[i])) * 1000
					worst = maxf(worst, d)
					seen += 1
					if d > 1 and not e.node in line:
						line.append(e.node)
		print("RIDE %s: everything opened: %d points, largest distance to the app %.4f mm %s" % [r, seen, worst, line])
	# a bend and backwards with the trailer, on the flat numbers of round 1
	var q: Ride = rides.truck
	var p: Array = longest().points[8]
	var n: Array = longest().points[9]
	q.put(p[0], p[1], atan2(n[1] - p[1], n[0] - p[0]))
	var fold := 0.0
	for i in 1500:
		q.go(.3, 1.0 if i > 600 else 0.0, dt)
		fold = maxf(fold, rad_to_deg(absf(angle_difference(q.cars[1].a, q.a))))
	print("RIDE truck in a bend: folded %.0f deg" % fold)
	q.put(p[0], p[1], atan2(n[1] - p[1], n[0] - p[0]))              # straight on the road again
	print("RIDE ", q.couple())
	for i in 1200:
		q.moves(dt)
	print("RIDE ", q.couple())
	var stood: Transform3D = q.cars[1].root.global_transform
	for i in 700:
		q.go(.3, 0, dt)
	print("RIDE the truck is %.1f m away, the trailer moved %.3f mm; %s" % [q.hook().distance_to(q.cars[1].at + Vector2(cos(q.cars[1].a), sin(q.cars[1].a)) * 6.32), stood.origin.distance_to(q.cars[1].root.global_position) * 1000, q.couple()])

func sea_check() -> void:
	for k_ in sea.kinds:
		sea.set_kind(k_)
		var worst := 0.0
		for c in sea.kinds[k_].check:
			sea.t = c[2]
			worst = maxf(worst, absf(sea.height(c[0], c[1], 4) - c[3]) * 1000)
		print("SEA %s: water height at 40 places and moments, largest distance to the app %.3f mm (waves %.1f m)" % [k_, worst, sea.kinds[k_].hs])
	for b in sea.boats:
		if b.crane:
			var worst := {}
			for c in b.d.cranes[0].check:
				b.crane.merge({"boom": c.pose[0], "jib": c.pose[1], "out": c.pose[2], "slew": c.pose[3]}, true)
				b.pose_crane()
				for m in c.at:
					var nm: String = b.d.cranes[0].nodes[m]
					var at: Vector3 = b.global_transform.affine_inverse() * (b.n[nm].get_parent().global_transform * b.n[nm].transform.origin)
					worst[m] = maxf(worst.get(m, 0.0), at.distance_to(v3(c.at[m])) * 1000)
			print("SEA crane of ", b.d.name, ", largest distance to the app in mm: ", worst)
			b.crane.merge({"boom": b.d.cranes[0].pose[0], "jib": b.d.cranes[0].pose[1], "out": 0.0, "slew": b.d.cranes[0].pose[3]}, true)
	# flat water: pushed over she rolls on her own period; full ahead, full helm
	sea.rows = []
	sea.set_process(false)
	var dt := 1.0 / 60
	for b in sea.boats:
		b.x = 4000.0 + b.y; b.y = -3000.0
		b.v = 0.0; b.z = 0.0; b.pitch = 0.0; b.roll = deg_to_rad(8); b.vr = 0.0; b.vz = 0.0; b.vp = 0.0; b.gas = 0; b.helm = 0; b.turn = 0.0
		var ups := []
		var was: float = b.roll
		for i in 60 * 40:
			b.go(dt)
			if was < 0 and b.roll >= 0:
				ups.append(i * dt)
			was = b.roll
		var T: float = (ups[2] - ups[0]) / 2 if ups.size() > 2 else 0.0
		b.gas = 1.0
		for i in 60 * 240:
			b.go(dt)
		var top: float = b.v / .5144
		b.helm = 1.0
		var lo := Vector2(1e9, 1e9); var hi := -lo
		for i in 60 * 400:
			b.go(dt)
			if i > 60 * 60:
				lo = lo.min(Vector2(b.x, b.y)); hi = hi.max(Vector2(b.x, b.y))
		print("SEA %s: rolls every %.2f s (the app: %.1f), lies %.3f m off her water line, %.1f knots (%.1f), circle %.0f m (%.0f), leans %.1f deg" % [b.d.name, T, b.d.figures.roll_period, b.z, top, b.d.kind.top, hi.x - lo.x, b.d.kind.turn_lengths * b.d.kind.length, rad_to_deg(b.roll)])
	# the boat as she is drawn against the water as it is, at her four ends: does she go with the wave she lies in?
	for k_ in Sea.TYPES:
		sea.set_kind(k_)
		for ahead in [0.0, .6]:
			for b in sea.boats:
				b.x = 4000.0; b.y = -3000.0; b.a = .4; b.gas = ahead; b.helm = 0; b.v = ahead * b.d.kind.top * .5144; b.turn = 0.0
				sea.t = 0
				sea.settle()
				b.v = ahead * b.d.kind.top * .5144
				var S := {"ends": [0.0, 0.0, 0.0], "sides": [0.0, 0.0, 0.0], "up": [0.0, 0.0, 0.0]}
				var off := 0.0
				var cnt := 0
				for i in 30 * 60:
					sea.t += 1.0 / 30
					b.go(1.0 / 30)
					if i < 150 or i % 3:
						continue
					var e := []
					for q in [Vector3(b.L * .4, 0, 0), Vector3(-b.L * .4, 0, 0), Vector3(0, 0, -b.B / 2), Vector3(0, 0, b.B / 2)]:
						var w: Vector3 = b.global_transform * q
						var h: float = sea.height(w.x, -w.z)
						e.append([w.y, h])
						off += pow(w.y - h, 2)
						cnt += 1
					for r in [["ends", e[0][0] - e[1][0], e[0][1] - e[1][1]], ["sides", e[2][0] - e[3][0], e[2][1] - e[3][1]], ["up", (e[0][0] + e[1][0] + e[2][0] + e[3][0]) / 4, (e[0][1] + e[1][1] + e[2][1] + e[3][1]) / 4]]:
						S[r[0]][0] += r[1] * r[2]; S[r[0]][1] += r[1] * r[1]; S[r[0]][2] += r[2] * r[2]
				var say := ""
				for q in ["up", "ends", "sides"]:
					say += "  %s %.2f" % [{"up": "up and down", "ends": "bow to stern", "sides": "side to side"}[q], S[q][0] / sqrt(maxf(S[q][1] * S[q][2], 1e-12))]
				print("SEA with the wave (1 = exactly, -1 = against it), %s, %s%s: %s; her water line is %.2f m off the water on average" % [k_, b.d.name, " under way" if ahead else "", say, sqrt(off / cnt)])
	# in each sea for four minutes: how much she moves; a crate lifted from the quay onto the deck
	for k_ in Sea.TYPES:
		sea.set_kind(k_)
		var line := "SEA in %s:" % k_
		for b in sea.boats:
			b.x = 4000.0; b.y = -3000.0; b.a = .4; b.gas = 0; b.helm = 0; b.v = 0; b.turn = 0.0
			sea.t = 0
			sea.settle()
			var m := [0.0, 0.0, 0.0]
			for i in 30 * 120:
				sea.t += 1.0 / 30
				b.go(1.0 / 30)
				if i > 300:
					m = [maxf(m[0], absf(b.z)), maxf(m[1], rad_to_deg(absf(b.pitch))), maxf(m[2], rad_to_deg(absf(b.roll)))]
			line += "  %s up/down %.2f m, nods %.1f, rolls %.1f deg" % [b.d.name, m[0], m[1], m[2]]
		print(line)
	sea.set_kind("NORTH_SEA")
	var b: Boat = sea.boats[0]
	b.x = 8.0; b.y = 6.6; b.a = 0.0; b.v = 0.0
	b.roll = 0; b.vr = 0
	print("SEA lift: ", lift_one(b))

func lift_one(b: Boat) -> String:                              # the crane worked by the program: from the quay onto her own deck
	var dt := 1.0 / 60
	var th: Node3D = sea.things[0]
	var out := ""
	var goal := func(at: Vector3, rope: float) -> void:
		var c: Dictionary = b.d.cranes[0]
		var foot := b.global_transform * v3(c.at)
		var to := at - foot
		var ly := -to.z * cos(b.a) - to.x * sin(b.a)
		var lx := to.x * cos(b.a) - to.z * -sin(b.a) * -1.0
		var want := rad_to_deg(atan2(ly, lx))
		if c.turn[0] < 0:
			want -= 180
		b.work("slew", clampf(angle_difference(deg_to_rad(b.crane.slew), deg_to_rad(want)) * 8, -1, 1), dt)
		var far := Vector2(to.x, to.z).length()
		var now := Vector2(b.tip().x - foot.x, b.tip().z - foot.z).length()
		b.work("boom", clampf((62 - b.crane.boom) * .3, -1, 1), dt)
		if b.crane.boom > 30:
			b.work("jib", clampf((now - far) * 3, -1, 1), dt)
		b.work("rope", clampf((rope - b.crane.rope) * 3, -1, 1), dt)
	var tick := func() -> void:
		sea.t += dt
		for x in sea.boats:
			x.go(dt) if x == b else null
		sea.loose(dt)
	b.gas = 0; b.helm = 0
	var top := th.global_position + Vector3(0, th.get_meta("high") + .42 * b.d.cranes[0].k, 0)
	for i in 60 * 45:
		goal.call(top, maxf(.4, b.tip().y - top.y) if i > 60 * 25 else .5)
		tick.call()
		if i > 60 * 26 and b.take([th]) == "on the hook":
			out += "hooked after %.0f s; " % (i * dt)
			break
	if b.load_ == null:
		return out + "never got the hook over it: hook %s, crate %s" % [b.hook_at, top]
	var lean := 0.0
	for i in 60 * 60:
		var on: Vector3 = b.global_transform * Vector3((b.d.deck[0] + b.d.deck[1]) / 2, b.d.deck[4], -(b.d.deck[2] + b.d.deck[3]) / 2)
		goal.call(on, (1.0 if i < 60 * 35 else 9.0))
		tick.call()
		lean = maxf(lean, absf(rad_to_deg(b.roll)))
		if i > 60 * 36 and b.load_.get_meta("rests", false):
			break
	out += b.take([]) + "; "
	for i in 200:
		tick.call()
	return out + "stands on her deck: %s, %.2f m over it; she leaned up to %.1f deg" % [(th.has_meta("on") and th.get_meta("on") == b), th.position.y - b.d.deck[4], lean]

func sea_shots(folder: String) -> void:
	hud.visible = false
	if opt.has("marks"):                                          # balls where the program says the water is: half of each must stand out of the drawn water
		var m := SphereMesh.new()
		m.radius = .25
		m.height = .5
		for i in 160:
			var x := MeshInstance3D.new()
			x.mesh = m
			var px: float = sea.boats[0].x - 14 + (i % 16) * 2.0
			var py: float = sea.boats[0].y - 24 + (i / 16) * 2.0
			x.position = Vector3(px, sea.height(px, py), -py)
			sea.add_child(x)
		var b0: Boat = sea.boats[0]
		cam.look_at_from_position(Vector3(b0.x - 6, 4, -b0.y + 27), Vector3(b0.x, .5, -b0.y + 8))
		sea.send()
		await snap(folder, "marks", cam.position, Vector3(b0.x, .5, -b0.y + 8))
		return
	var only: String = opt.get("only", "")
	var dt := 1.0 / 30
	var b: Boat = sea.boats[0]
	b.crane.merge({"boom": 48.0, "jib": 10.0, "out": .8, "slew": 90.0 if b.d.cranes[0].turn[0] > 0 else -90.0, "rope": 2.2}, true)
	sea.boats[1].x = -90.0; sea.boats[1].y = -60.0; sea.boats[1].a = -.5
	for i in 30 * 22:
		sea.boats[1].gas = 1.0
		sea.boats[1].helm = .35
		sea.boats[2].gas = .8
		sea.step(dt)
	var c: Boat = sea.boats[1]
	var u: Boat = sea.boats[2]
	var P := func(q: Boat, lx: float, ly: float, h: float) -> Vector3: return Vector3(q.x + cos(q.a) * lx - sin(q.a) * ly, h, -(q.y + sin(q.a) * lx + cos(q.a) * ly))
	for r in [["work_boat", P.call(b, 17, -15, 6.5), P.call(b, 0, 2, 2.6)], ["crane", P.call(b, 1, -9, 4.5), P.call(b, 6, 4, 4.0)], ["crew_boat", P.call(c, 26, -20, 4.0), P.call(c, 0, 0, 2.0)], ["crew_boat_air", P.call(c, -50, -30, 38), P.call(c, -14, 0, 0)],
			["supply_ship", P.call(u, 70, -62, 12), P.call(u, 0, 0, 6)], ["water", P.call(c, 14, -30, 2.2), P.call(c, 80, -140, 0)], ["quay", Vector3(-34, 14, 8), Vector3(12, 2, -14)]]:
		if only == "" or r[0] in only.split(","):
			cam.look_at_from_position(r[1], r[2])
			sea.send()
			sea.paint.queue_redraw()
			await snap(folder, r[0], r[1], r[2])

func sea_measure() -> void:
	var secs := maxf(float(opt.measure), 1.0)
	var out := "Fresing game trial (study 0911, round 2)\nmap: sea   card: %s   driver: %s   window: %s\nloading: %s\n\n" % [RenderingServer.get_video_adapter_name(), OS.get_video_adapter_driver_info(), get_window().size, JSON.stringify(times)]
	out += "sea | view | pictures/s | slowest 1 in 100 (ms) | card (ms) | one step of boats and waves (ms) | million triangles\n"
	for kd in Sea.TYPES:
		sea.set_kind(kd)
		sea.settle()
		for view in ["beside the crew boat", "from the air"]:
			var ms := []
			var gpu := 0.0; var own := 0.0; var pr := 0.0; var t := 0.0
			var c: Boat = sea.boats[1]
			c.x = -40.0; c.y = -60.0; c.a = -.6; c.v = 9.0
			hud.text = "Measuring - do not touch anything (%s, %s)" % [kd, view]
			while t < secs + .5:
				var t0 := Time.get_ticks_usec()
				c.gas = 1.0; c.helm = .3
				sea.boats[2].gas = .5
				sea.step(minf(1.0 / 60, .05))
				own += (Time.get_ticks_usec() - t0) / 1000.0
				var eye := Vector3(c.x + 24 * cos(c.a - 1.0), 5.0 if view[0] == "b" else 80.0, -(c.y + 24 * sin(c.a - 1.0)))
				eye.y = maxf(eye.y, sea.height(eye.x, -eye.z) + 1.5)
				cam.look_at_from_position(eye, Vector3(c.x, 1.5, -c.y))
				await get_tree().process_frame
				var d := (Time.get_ticks_usec() - t0) / 1000.0
				t += d / 1000.0
				if t > .5:
					ms.append(d)
					gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
					pr += Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
			ms.sort()
			var n: float = maxi(ms.size(), 1)
			out += "%s | %s | %.0f | %.1f | %.1f | %.2f | %.2f\n" % [kd, view, n / maxf(t - .5, .001), ms[int((n - 1) * .99)], gpu / n, own / n, pr / n / 1e6]
	write_result(out)

func press(k: Key, secs: float) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.keycode = k
		e.pressed = down
		Input.parse_input_event(e)
		for i in int(secs * 60) if down else 2:
			await get_tree().physics_frame

func keys_check() -> void:                                   # the keys themselves, as a hand would press them
	RenderingServer.render_loop_enabled = false                  # no pictures needed; run with --fixed-fps 60
	if sea:
		var b: Boat = sea.boats[0]
		var c0 := b.crane.duplicate()
		for k in [KEY_J, KEY_I, KEY_O, KEY_M, KEY_F]:
			await press(k, 1.5)
		var out := {}
		for q in c0:
			out[q] = snappedf(b.crane[q] - c0[q], .01)
		print("KEYS crane moved by ", out)
		await press(KEY_H, .1)
		print("KEYS H: ", sea.hud().split("\n")[-1].left(120))
		await press(KEY_G, .1)
		print("KEYS G: ", sea.title if "title" in sea else sea.hud().split("\n")[-1].left(90))
		await press(KEY_TAB, .1)
		b = sea.boats[1]
		var at := Vector2(b.x, b.y)
		await press(KEY_W, 12)
		print("KEYS second boat after 12 s ahead: %.1f knots, %.0f m further" % [b.v / .5144, at.distance_to(Vector2(b.x, b.y))])
		await press(KEY_SPACE, .1)
	else:
		who = "fork"
		for r in rides:
			await press(KEY_TAB, .1)
			var q: Ride = rides[who]
			var at := Vector2(q.x, q.y)
			for i in q.list().size():
				await press(KEY_1 + i, .1)
			for i in 200:
				await get_tree().physics_frame
			var open := []
			for e in q.list():
				open.append("%s %.1f" % [e[1], q.list()[0][0].open.get(e[1], e[0].open.get(e[1], [9]))[0]])
			await press(KEY_S, 2.0)
			print("KEYS %s (%s): backwards %.1f m, open: %s" % [r, who, at.distance_to(Vector2(q.x, q.y)), open])
		await press(KEY_TAB, .1)
		var q: Ride = rides.truck
		var t: Node3D = q.cars[1].n["door_rl"]
		walker.global_position = t.global_position + q.cars[1].root.global_transform.basis.x * -1.2
		var was: float = q.cars[1].open.door_rl[1] + q.cars[1].open.door_rr[1]
		await press(KEY_SPACE, .1)
		print("KEYS on foot (%s) at the trailer's door: %s -> %s" % [who, was, q.cars[1].open.door_rl[1] + q.cars[1].open.door_rr[1]])
	get_tree().quit()

func peek() -> void:                                         # plays by itself for a moment (--peek=<folder>), one picture with the help on it
	for i in 25:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(opt.peek + "/peek_%s_%s.png" % [opt.map, opt.get("who", "")])
	get_tree().quit()

func write_result(out: String) -> void:
	var path := OS.get_executable_path().get_base_dir() + "/result_%s.txt" % opt.map
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f:
		f.store_string(out)
		f.close()
	print(out)
	hud.text = out + "\nWritten to %s\nEsc = close" % path
	busy = false
	set_process(false)
	if opt.has("quit"):
		get_tree().quit()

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
	var tp: Vector3 = rides.truck.cars[0].root.global_position
	var far: float = map.rect[2]
	var L: Array = longest().points
	var a := L[L.size() / 3] as Array
	var b := L[L.size() / 3 + 12] as Array
	var rows := [["yard", o + Vector3(-19, 5, 6), o + Vector3(0, 2.5, -9)], ["forklift", fp + Vector3(3.6, 1.7, 3.4), fp + Vector3(.2, 1.3, 0)], ["two_metres", fp + Vector3(.6, 1.6, 2.6), fp + Vector3(-.3, 1.1, 0)],
		["inside", o + Vector3(33, 2.6, -3.5), o + Vector3(4, 2.4, -12)], ["truck", tp + Vector3(-8, 3.2, -6), tp + Vector3(1, 1.8, 4)], ["street", Vector3(a[0], high(a[0], a[1]) + 2.2, -a[1]), Vector3(b[0], high(b[0], b[1]) + 1.5, -b[1])],
		["map", Vector3(-far * .75, 170, far * .75), Vector3(0, -20, 0)], ["film", (film.global_position if film else o) + Vector3(3, 4, 9), (film.global_position if film else o) + Vector3(2.5, 2.2, -1.5)]]
	for r in rides:                                               # round 2: everything on them open
		var q: Ride = rides[r]
		for i in q.list().size():
			if q.list()[i][1] != "legs":
				q.toggle(i)
		for i in 1300:
			q.moves(1.0 / 120)
		var c: Ride.Car = q.cars[-1]
		var B := c.root.global_transform
		var side := -1.0 if r in ["truck", "site", "low", "bus"] else 1.0
		if q.cars.size() > 1:
			rows.append([r + "_open", B * Vector3(c.d.size.rear - (7.5 if r != "site" else 13.0), 3.4, side * (-6.0 if r != "site" else -2.5)), B * Vector3(c.d.size.rear + 5, 1.6 if r != "site" else 2.6, 0)])
			rows.append([r + "_cab", B * Vector3(16.5, 2.6, 8.5), B * Vector3(7.5, 1.6, 0)])
		else:
			rows.append([r + "_open", B * Vector3(c.d.size.front + 5, 2.4, 7.5 if r == "bus" else 2.6), B * Vector3(-1.5, 1.2, 0)])
	var h: Array = humps[2]
	rows.append(["humps", Vector3(h[0] - 14 * cos(h[2]) + 5, high(h[0], h[1]) + 3.4, -(h[1] - 14 * sin(h[2])) + 4), Vector3(h[0], high(h[0], h[1]) + .3, -h[1])])
	var tree := P_near_tree()
	rows.append(["trees", tree + Vector3(16, 3.0, 12), tree + Vector3(0, 4.0, 0)])
	rows.append(["trees_far", tree + Vector3(60, 9.0, 50), tree + Vector3(0, 4.0, 0)])
	for r in rows:
		if only == "" or r[0] in only.split(","):
			await snap(folder, r[0], r[1], r[2])

func inspect(folder: String) -> void:                        # every vehicle from close by: standing, steering, on a hump; the traffic's three levels side by side
	hud.visible = false
	var only: String = opt.get("only", "")
	var home := {}
	for r in rides:
		var q: Ride = rides[r]
		home[r] = [q.x, q.y, q.a]
	for r in rides:
		if only != "" and not r in only.split(","):
			continue
		for o in rides:
			rides[o].visible = o == r
		var q: Ride = rides[r]
		var hx: Array = humps[2]
		var L: Array = longest().points
		var s0 := near_line(hx[0], hx[1])
		var p := on_line(L, s0 - 30, 0)
		var f := on_line(L, s0 - 29, 0) - p
		q.put(p.x, p.y, f.angle())
		for i in int(opt.get("steps", "330")):
			q.v = 6.0
			q.go(1, .0 if i < 280 else 1.0, 1.0 / 60)
		q.moves(.01)
		set_traffic(0)
		for i in q.cars.size():
			var c: Ride.Car = q.cars[i]
			var B := c.root.global_transform
			var m: float = (c.d.size.front + c.d.size.rear) / 2
			var l: float = c.d.size.front - c.d.size.rear
			for w in [["left", Vector3(m + l * .2, 1.6, -l * .62 - 2), Vector3(m, 1.1, 0)], ["right", Vector3(m - l * .2, 1.6, l * .62 + 2), Vector3(m, 1.1, 0)], ["front", Vector3(c.d.size.front + 4.5, 1.8, -3.5), Vector3(c.d.size.front - 2, 1.2, 0)], ["rear", Vector3(c.d.size.rear - 4.5, 2.2, 3.5), Vector3(c.d.size.rear + 2, 1.2, 0)], ["low", Vector3(c.d.axles[-1].x + 2.6, .45, -3.4), Vector3(c.d.axles[-1].x, .6, 0)]]:
				await snap(folder, "%s%d_%s" % [r, i, w[0]], B * w[1], B * w[2])
	if only == "" or "traffic" in only.split(","):
		for o in rides:
			rides[o].visible = false
		var i := 0
		for nm in traffic:
			var c: Array = longest().points[60 + 12 * i]
			var h := high(c[0], c[1]) + 30
			for lv in 3:
				for m in traffic:
					for x in traffic[m].mm:
						x.visible_instance_count = 0
				var mm: MultiMesh = traffic[nm].mm[lv]
				mm.instance_count = 1
				mm.visible_instance_count = 1
				mm.set_instance_transform(0, Transform3D(Basis(), Vector3(c[0], h, -c[1])))
				mm.set_instance_color(0, Color(.5, .05, .03))
				set_process(false)
				var z: Dictionary = traffic[nm].info.size
				var l: float = z.front - z.rear
				await snap(folder, "t_%s_%d" % [nm, lv], Vector3(c[0] + z.front + l * .35, h + 3, -c[1] - l * .6 - 2), Vector3(c[0] + (z.front + z.rear) / 2, h + 1.2, -c[1]))
			i += 1

func measure() -> void:                                       # the same way through the map with 20, 160, 640 trucks; the result beside the program
	var secs := float(opt.get("measure", "4")) if float(opt.get("measure", "4")) > 0 else 4.0
	var L: Array = longest().points
	var out := "Fresing game trial (study 0911, round 2)\nmap: %s   card: %s   driver: %s   window: %s\nloading: %s\n\n" % [opt.map, RenderingServer.get_video_adapter_name(), OS.get_video_adapter_driver_info(), get_window().size, JSON.stringify(times)]
	out += "view | vehicles | pictures/s | slowest 1 in 100 (ms) | card (ms) | draw calls | million triangles\n"
	for tr in [20, 160, 640, -640]:
		levels_on = tr > 0                                      # the last one: every vehicle in full, as in round 1
		tr = absi(tr)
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
				hud.text = "Measuring - do not touch anything (%s, %d vehicles)" % [view, tr]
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
			out += "%s | %d | %.0f | %.1f | %.1f | %.0f | %.2f\n" % [view + ("" if levels_on else ", all in full"), tr, n / maxf(t - .5, .001), ms[int((n - 1) * .99)] if ms.size() else 0.0, gpu / n, dc / n, pr / n / 1e6]
	set_traffic(20)
	write_result(out)
