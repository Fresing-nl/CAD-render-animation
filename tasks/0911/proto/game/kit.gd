class_name Kit
extends RefCounted
# Puts a truck or trailer together from the app's own parts by the app's own rules (kit.json + kit.bin, made by make_kit.py).

var designs := {}                        # name -> what kit.json says about it
var trucks := []
var trailers := []
var looks := []
var meshes := []
var blob: PackedByteArray
var glass: StandardMaterial3D
var orm: ImageTexture
# what no vehicle of the app has yet: tonnes, height of the middle of its weight, how often it bobs a second
const WEIGHS := {"tractor": [8.5, 1.15, 1.7], "rigid": [12.0, 1.5, 1.6], "semi_low": [14.0, 1.1, 1.8], "semi_flat": [12.0, 1.4, 1.6], "semi_container": [11.0, 1.4, 1.6], "semi": [17.0, 1.8, 1.5]}
const PAINTS := [["White", "e6e6e2"], ["Silver", "a4a9ad"], ["Grey", "4b5054"], ["Black", "121314"], ["Red", "b01712"], ["Orange", "e0600c"], ["Yellow", "f0b400"], ["Green", "1d6b34"], ["Light green", "7fae3a"], ["Blue", "174e9c"],
	["Light blue", "5b9ad0"], ["Dark blue", "14264a"], ["Turquoise", "1b8a8a"], ["Wine", "5a1220"], ["Purple", "5a3a86"], ["Sand", "c9b28a"]]

static func v3(q) -> Vector3:
	return Vector3(q[0], q[2], -q[1])

func open(folder: String) -> bool:
	if not FileAccess.file_exists(folder.path_join("kit.json")):
		return false
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("kit.json")))
	blob = FileAccess.get_file_as_bytes(folder.path_join("kit.bin"))
	looks = d.looks
	meshes = d.meshes
	for q in d.designs:
		designs[q.design] = q
		(trucks if q.kind == "truck" else trailers).append(q.design)
	glass = StandardMaterial3D.new()
	glass.albedo_color = Color(.05, .07, .07, .35)
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.roughness = .05
	glass.cull_mode = BaseMaterial3D.CULL_DISABLED
	var im := Image.create(looks.size(), 1, false, Image.FORMAT_RGB8)
	for i in looks.size():
		im.set_pixel(i, 0, Color(1, looks[i][2], looks[i][3]))
	orm = ImageTexture.create_from_image(im)
	return true

# --- choices ---

func usual(design: String) -> Dictionary:
	return designs[design].usual.duplicate()

func fits(design: String, c: Dictionary, f: String, o) -> String:        # "" or why this choice does not go with the others
	for q in designs[design].no:
		if (q[0] == f and same(q[1], o) and same(c[q[2]], q[3])) or (q[2] == f and same(q[3], o) and same(c[q[0]], q[1])):
			return q[4] if q[4] else "does not go together"
	return ""

static func same(a, b) -> bool:
	return typeof(a) == typeof(b) and a == b

func settle(design: String, c: Dictionary, hold := "") -> Array:           # what does not go with what one just chose gives way; -> which did
	var gave := []
	for i in 6:
		var bad := []
		for q in designs[design].no:
			if same(c[q[0]], q[1]) and same(c[q[2]], q[3]):
				bad = q
				break
		if not bad:
			break
		var f: String = bad[0] if bad[2] == hold else bad[2]
		var all := [designs[design].usual[f]]
		for x in designs[design].fields:
			if x.id == f:
				for o in x.options:
					all.append(o[0])
		for o in all:
			if fits(design, c, f, o) == "":
				c[f] = o
				break
		gave.append(f)
	return gave

func draw(design: String, r: RandomNumberGenerator) -> Dictionary:         # choices at random, the usual ones more often (the app's own weights)
	var c := {}
	for f in designs[design].fields:
		var w := []
		for o in f.options:
			w.append(o[2])
		c[f.id] = f.options[r.rand_weighted(PackedFloat32Array(w))][0]
	settle(design, c)
	return c

func paint(r: RandomNumberGenerator) -> Color:
	return Color(PAINTS[r.randi() % PAINTS.size()][1])

func any(r: RandomNumberGenerator) -> Array:                              # [[design, choices, cab colour, body colour], …]: a truck and, behind a tractor, a trailer
	var t: String = trucks[r.randi() % trucks.size()]
	var one := [t, draw(t, r), paint(r), paint(r) if r.randf() < .5 else Color("e6e6e2")]
	if one[1].get("body", "tractor") != "tractor":
		return [one]
	var s: String = trailers[r.randi() % trailers.size()]
	var c := paint(r) if r.randf() < .7 else Color("e6e6e2")
	return [one, [s, draw(s, r), c, c]]

# --- from choices to parts ---

func facts(design: String, c: Dictionary) -> Dictionary:
	var out := {"parts": {}, "axle": {}, "move": {}, "pivot": {}, "size": {}, "steer": [], "couplings": {}, "hitch": null}
	for r in designs[design].rules:
		if r.any != null:
			var mine := []
			for f in r.on:
				mine.append(c[f])
			var yes := false
			for o in r.any:
				var all := true
				for i in o.size():
					if not same(o[i], mine[i]):
						all = false
						break
				if all:
					yes = true
					break
			if not yes:
				continue
		for p in r.parts:
			out.parts.get_or_add(p[0], []).append(p)
		for f in r.facts:
			if f[0] in ["axle", "move", "pivot", "size"]:
				out[f[0]][f[1]] = f[2]
			else:
				out[f[0]] = f[2]
	return out

func arrays(rows: Array, lv: int, to := Vector3.ZERO, into: Array = [null, null]) -> Array:      # [solid, glass]: the parts of one node in one piece
	for p in rows:
		var two = meshes[int(p[1])][lv]
		if two == null:
			continue
		var B := Basis(Vector3(p[3][0], 0, 0), Vector3(0, 0, -p[3][1]), Vector3(0, 1, 0))      # (the app's x, y, z, mirrored or not, in the engine's)
		var T := Transform3D(B, v3(p[2]) + to)
		for g in 2:
			var q = two[g]
			if q == null:
				continue
			var at := int(q[0])
			var n := int(q[1])
			var m := int(q[2])
			var V: PackedVector3Array = T * blob.slice(at, at + n * 12).to_vector3_array()
			var N: PackedVector3Array = Transform3D(B) * blob.slice(at + n * 12, at + n * 24).to_vector3_array()
			var U: PackedVector2Array = blob.slice(at + n * 24, at + n * 32).to_vector2_array()
			var I: PackedInt32Array = blob.slice(at + n * 32, at + n * 32 + m * 4).to_int32_array()
			if p[3][0] * p[3][1] < 0:
				I.reverse()
			if into[g] == null:
				var a := []
				a.resize(Mesh.ARRAY_MAX)
				a[Mesh.ARRAY_VERTEX] = V
				a[Mesh.ARRAY_NORMAL] = N
				a[Mesh.ARRAY_TEX_UV] = U
				a[Mesh.ARRAY_INDEX] = I
				into[g] = a
			else:
				var a: Array = into[g]
				var had: int = a[Mesh.ARRAY_VERTEX].size()
				for i in I.size():
					I[i] += had
				a[Mesh.ARRAY_VERTEX].append_array(V)
				a[Mesh.ARRAY_NORMAL].append_array(N)
				a[Mesh.ARRAY_TEX_UV].append_array(U)
				a[Mesh.ARRAY_INDEX].append_array(I)
	return into

func colours(cab: Color, body: Color) -> ImageTexture:                    # one pixel a look, four rows: cab, body, its rear, a crane
	var im := Image.create(looks.size(), 4, false, Image.FORMAT_RGB8)
	for i in looks.size():
		var k: String = looks[i][0]
		var own := Color(looks[i][1][0], looks[i][1][1], looks[i][1][2]).linear_to_srgb()
		for z in 4:
			im.set_pixel(i, z, own if k != "body" and k != "tarp" else (cab if z == 0 else (body if z < 3 else Color("e0600c"))))
	return ImageTexture.create_from_image(im)

func skin(cab: Color, body: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = colours(cab, body)
	m.roughness_texture = orm
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	m.metallic_texture = orm
	m.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
	m.metallic = 1.0
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	return m

func mesh(two: Array, solid: Material) -> ArrayMesh:
	var m := ArrayMesh.new()
	for g in 2:
		if two[g] != null:
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, two[g])
			m.surface_set_material(m.get_surface_count() - 1, solid if g == 0 else glass)
	return m

func info(design: String, c: Dictionary, F: Dictionary) -> Dictionary:     # the same as <vehicle>.json
	var kind: String = designs[design].kind
	var w: Array = WEIGHS.get(kind, WEIGHS.semi) if kind != "truck" else WEIGHS["tractor" if c.get("body", "tractor") == "tractor" else "rigid"]
	var ax := []
	for i in F.axle.size():
		ax.append(F.axle[float(i)] if F.axle.has(float(i)) else F.axle[i])
	return {"name": design, "kind": kind, "axles": ax, "size": F.size, "steer": F.steer, "couplings": F.couplings, "hitch": F.hitch, "moves": F.move, "tonnes": w[0], "high": w[1], "bob": w[2]}

func build(design: String, c: Dictionary, cab: Color, body: Color) -> Array:     # -> [numbers, nodes]
	var F := facts(design, c)
	var d := info(design, c, F)
	var root := Node3D.new()
	root.name = design
	var ids := {"": root}
	var todo: Array = F.parts.keys()
	for k in F.move:                                                # (a hinge without parts of its own still carries others)
		if not k in todo:
			todo.append(k)
	var solid := skin(cab, body)
	var guard := 0
	while todo and guard < 500:
		guard += 1
		var n: String = todo.pop_front()
		var up: String = F.move[n].on if F.move.has(n) else ""
		if up == "body":
			up = ""
		if up and not ids.has(up):
			todo.append(n)
			continue
		var x := MeshInstance3D.new()
		x.name = Ride.key(n)
		x.position = v3(F.pivot.get(n, [0, 0, 0])) - (v3(F.pivot.get(up, [0, 0, 0])) if up else Vector3.ZERO)
		if F.parts.has(n):
			x.mesh = mesh(arrays(F.parts[n], 0), solid)
		ids[up].add_child(x)
		ids[n] = x
	return [d, root]

func whole(design: String, c: Dictionary) -> Array:                       # for traffic: the light parts in one piece -> [numbers, [solid, glass], the same for far away]
	var F := facts(design, c)
	var two: Array = [null, null]
	var far: Array = [null, null]
	for n in F.parts:
		arrays(F.parts[n], 1, v3(F.pivot.get(n, [0, 0, 0])), two)
		arrays(F.parts[n], 2, v3(F.pivot.get(n, [0, 0, 0])), far)
	return [info(design, c, F), two, far]

func fewer(two: Array, share: float) -> Array:                            # the same with fewer triangles, for further away
	var im := ImporterMesh.new()
	im.add_surface(Mesh.PRIMITIVE_TRIANGLES, two[0])
	im.generate_lods(60, 25, [])
	var I: PackedInt32Array = two[0][Mesh.ARRAY_INDEX]
	var best := I
	for i in im.get_surface_lod_count(0):
		var J := im.get_surface_lod_indices(0, i)
		if J.size() >= I.size() * share or best.size() > J.size() and best.size() > I.size() * share * 2:
			best = J
	var a: Array = two[0].duplicate()
	a[Mesh.ARRAY_INDEX] = best
	return [a, two[1]]
