# Study 0793: Godot reads one test model (scene.glb + model.json) while it runs, as a finished program would.
#   godot --path <this folder> -- --job=<job.json> --mode=measure|live
# measure: turns the camera (plain, then with Godot's best live light), moves a joint, takes a still, writes the result.
# live: listens on this PC only (127.0.0.1) for joint values / hidden parts / other looks and answers each message once
# it is on the picture. Fresing x, y, z (metres, Z up) = Godot x, z, -y.
extends Node3D

var job := {}
var mode := "measure"
var res := {"program": "Godot", "notes": [], "done": false}
var info := {}
var parts := []            # the parts' nodes, in model.json's order
var joints := {}           # name -> [node, axis, is_slide, rest position]
var cam: Camera3D
var env: Environment
var eye: Vector3
var target: Vector3

func v3(a) -> Vector3:
	return Vector3(a[0], a[2], -a[1])

func save() -> void:
	var f := FileAccess.open(job.out + ".part", FileAccess.WRITE)
	f.store_string(JSON.stringify(res, " "))
	f.close()
	DirAccess.rename_absolute(job.out + ".part", job.out)

func fail(text: String) -> void:
	res["error"] = text
	save()
	get_tree().quit(1)

func _ready() -> void:
	var job_path := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--job="):
			job_path = a.substr(6)
		elif a.begins_with("--mode="):
			mode = a.substr(7)
	job = JSON.parse_string(FileAccess.get_file_as_string(job_path))
	res["version"] = Engine.get_version_info().string
	res["model"] = job.model
	res["card"] = RenderingServer.get_video_adapter_name()
	res["driver"] = OS.get_video_adapter_driver_info()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	if job.has("size"):
		get_window().size = Vector2i(int(job.size[0]), int(job.size[1]))
		get_window().position = Vector2i.ZERO
	if not load_model():
		return
	light()
	if mode == "live":
		live()
	else:
		await measure()
		res["done"] = true
		save()
		get_tree().quit()

func load_model() -> bool:
	var t := Time.get_ticks_msec()
	info = JSON.parse_string(FileAccess.get_file_as_string(job.folder + "/model.json"))
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	var err := doc.append_from_file(job.folder + "/scene.glb", st)
	if err != OK:
		fail("the model file was not read: %s" % error_string(err))
		return false
	res["read_s"] = (Time.get_ticks_msec() - t) / 1000.0
	var root := doc.generate_scene(st)
	add_child(root)
	res["load_s"] = (Time.get_ticks_msec() - t) / 1000.0
	var by_name := {}
	var todo := [root]
	while todo:
		var n: Node = todo.pop_back()
		by_name[String(n.name)] = n
		todo.append_array(n.get_children())
	for k in info.rows.size():
		parts.append(by_name.get("p%05d" % k))
	res["parts"] = parts.size() - parts.count(null)
	for j in info.joints:                      # a joint: an empty node the parts it moves hang on
		var n := Node3D.new()
		add_child(n)
		n.global_position = v3(j.origin)
		joints[j.id] = [n, v3(j.axis).normalized(), j.kind == "slide", n.position]
	for j in info.joints:
		if j.rides_on != null:
			joints[j.id][0].reparent(joints[j.rides_on][0])
			joints[j.id][3] = joints[j.id][0].position
	for k in info.rows.size():
		var jn = info.rows[k].joint
		if jn != null and parts[k] != null:
			parts[k].reparent(joints[jn][0])
	res["ready_s"] = (Time.get_ticks_msec() - t) / 1000.0
	return true

func light() -> void:
	var L = info.light
	var im := Image.load_from_file(job.folder + "/" + L.sky)
	var sky := Sky.new()
	var mat := PanoramaSkyMaterial.new()
	mat.panorama = ImageTexture.create_from_image(im)
	sky.sky_material = mat
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.sky_rotation = Vector3(0, PI, 0)       # the picture's middle is Fresing's +Y = Godot's -Z
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = pow(2.0, L.exposure_ev)
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var e = L.sun_irradiance
	var top: float = max(e[0], max(e[1], e[2]))
	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, -v3(L.sun_from), Vector3.UP)
	sun.light_color = Color(e[0] / top, e[1] / top, e[2] / top).linear_to_srgb()
	sun.light_energy = top / PI                # Godot's energy 1 lights a white matte face to 1
	sun.light_angular_distance = 0.545
	sun.shadow_enabled = true
	var c = info.camera
	eye = v3(c.eye)
	target = v3(c.target)
	sun.directional_shadow_max_distance = eye.distance_to(target) * 2.2
	cam = Camera3D.new()
	add_child(cam)
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.fov = c.fov_x_deg
	cam.near = c.near
	cam.far = c.far
	cam.look_at_from_position(eye, target)
	cam.make_current()

func turn_camera(deg: float) -> void:
	cam.look_at_from_position(target + (eye - target).rotated(Vector3.UP, deg_to_rad(deg)), target)

func set_joint(jn: String, v: float) -> void:
	var j = joints[jn]
	if j[2]:
		j[0].position = j[3] + j[1] * v
	else:
		j[0].basis = Basis(j[1], v)

func best_light(on: bool) -> void:
	env.ssao_enabled = on
	env.ssil_enabled = on
	env.ssr_enabled = on
	env.sdfgi_enabled = on
	env.sdfgi_use_occlusion = true
	env.sdfgi_max_distance = eye.distance_to(target) * 2.5
	get_viewport().use_taa = on
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED if on else Viewport.MSAA_4X

func pictures(n: int, each: Callable, budget_s := 25.0) -> Dictionary:
	var rid := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	var ms := []
	var gpu := 0.0
	var t0 := Time.get_ticks_usec()
	var last := t0
	for k in n:
		each.call(k)
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		ms.append((now - last) / 1000.0)
		last = now
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(rid)
		if (now - t0) / 1e6 > budget_s and k >= 10:
			break
	var used := ms.slice(3)
	var sum := 0.0
	for x in used:
		sum += x
	var sorted := used.duplicate()
	sorted.sort()
	var mean := sum / used.size()
	return {"n": used.size(), "mean_ms": snappedf(mean, 0.01), "median_ms": snappedf(sorted[sorted.size() / 2], 0.01),
		"slowest10_ms": snappedf(sorted[int(sorted.size() * 0.95)], 0.01), "pictures_per_s": snappedf(1000.0 / mean, 0.1),
		"card_ms": snappedf(gpu / ms.size(), 0.01)}

func still(file: String) -> void:
	await pictures(90, func(_k): pass, 40.0)
	DirAccess.make_dir_recursive_absolute(job.pics)
	get_viewport().get_texture().get_image().save_png(job.pics + "/" + file)

func measure() -> void:
	res["view"] = [get_viewport().size.x, get_viewport().size.y]
	best_light(false)
	var t := Time.get_ticks_msec()
	await pictures(30, func(_k): pass)
	res["first_pictures_s"] = (Time.get_ticks_msec() - t) / 1000.0
	res["plain"] = await pictures(300, func(k): turn_camera(1.2 * (k + 1)))
	turn_camera(0)
	res["draw_calls"] = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	res["drawn_objects"] = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME)
	save()
	await still("plain.png")
	best_light(true)
	await pictures(30, func(_k): pass)
	res["turning"] = await pictures(300, func(k): turn_camera(1.2 * (k + 1)))
	turn_camera(0)
	save()
	var jn := ""
	for want in ["Slew", "Carousel"]:
		for n in joints:
			if jn == "" and n.ends_with(want):
				jn = n
	if jn != "":
		res["joint"] = await pictures(200, func(k): set_joint(jn, deg_to_rad(0.5) * (k + 1)))
		res["joint"]["joint"] = jn
		set_joint(jn, 0.0)
	res["card_memory_MB"] = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0
	save()
	if job.has("check"):                       # where parts land at given joint values (kit_run.py compares)
		var got := []
		for c in job.check:
			for n in c.joints:
				set_joint(n, c.joints[n])
			var p: Vector3 = parts[c.part].global_position
			got.append([p.x, -p.z, p.y])
			for n in c.joints:
				set_joint(n, 0.0)
		res["check"] = got
	await still("live.png")

func live() -> void:
	best_light(job.get("best", true))
	var s := PacketPeerUDP.new()
	var err := s.bind(int(job.get("port", 47930)), "127.0.0.1")
	if err != OK:
		fail("the connection could not be opened: %s" % error_string(err))
		return
	res["listening"] = true
	save()
	var looks := {}
	while true:
		await get_tree().process_frame
		var answers := []
		while s.get_available_packet_count() > 0:
			var m = JSON.parse_string(s.get_packet().get_string_from_utf8())
			if m == null:
				continue
			for n in m.get("joints", {}):
				if joints.has(n):
					set_joint(n, m.joints[n])
			for k in m.get("hide", {}):
				parts[int(k)].visible = not m.hide[k]
			for k in m.get("look", {}):
				var c = m.look[k]
				var key := str(c)
				if not looks.has(key):
					var mt := StandardMaterial3D.new()
					mt.albedo_color = Color(c[0], c[1], c[2]).linear_to_srgb()
					mt.roughness = 0.5
					looks[key] = mt
				parts[int(k)].material_override = looks[key]
			answers.append([m.get("id"), s.get_packet_ip(), s.get_packet_port()])
			if m.get("close", false):
				get_tree().quit()
				return
		if answers:
			await RenderingServer.frame_post_draw
			for a in answers:
				s.set_dest_address(a[1], a[2])
				s.put_packet(JSON.stringify({"id": a[0]}).to_utf8_buffer())
