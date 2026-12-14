# Task 0680: what the game engine's own physics costs per 60 Hz tick (Godot 4.5 headless, Jolt or Godot Physics).
#   godot --headless --path . --fixed-fps 60 -s measure.gd -- <case> [n]
# Each tick's wall time is timed (headless + --fixed-fps: no waiting, no drawing); "empty" = the engine's own floor.
# cases: empty, pendulum (a 1.5 t crate on a 1.1 m pin joint under a trolley that runs 0.6 m/s and stops at once)
#        rope n [link kg] (n capsule links of 0.1 m pinned in a chain under the trolley, a 1.5 t crate at its end)
#        boxes n (n loose 0.5 m boxes dropped on a floor: collisions)
extends SceneTree

var case := "pendulum"
var n := 30
var link_mass := 2.0
var trolley: AnimatableBody3D
var load: RigidBody3D
var frame := 0
var times := []
var t_prev := 0
var cross := []
var last_dx := 0.0

func box_shape(size: Vector3) -> CollisionShape3D:
	var c := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = size
	c.shape = b
	return c

func _initialize():
	pass

func build():
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: case = args[0]
	if args.size() > 1: n = int(args[1])
	if args.size() > 2: link_mass = float(args[2])
	var root := Node3D.new()
	get_root().add_child(root)
	trolley = AnimatableBody3D.new()
	trolley.sync_to_physics = false
	trolley.add_child(box_shape(Vector3(0.75, 0.75, 0.3)))
	trolley.position = Vector3(0, 5, 0)
	root.add_child(trolley)
	if case == "empty":
		return
	if case == "boxes":
		var floor := StaticBody3D.new()
		floor.add_child(box_shape(Vector3(40, 1, 40)))
		floor.position = Vector3(0, -0.5, 0)
		root.add_child(floor)
		for i in n:
			var b := RigidBody3D.new()
			b.add_child(box_shape(Vector3(0.5, 0.5, 0.5)))
			b.position = Vector3((i % 10) * 0.7 - 3.0, 1.0 + (i / 100) * 0.7, ((i / 10) % 10) * 0.7 - 3.0)
			b.rotation = Vector3(0.1 * i, 0.2 * i, 0.0)
			root.add_child(b)
		return
	var top := trolley
	var top_y := 5.0 - 0.15
	var links := 1 if case == "pendulum" else n
	var seg := 1.1 if case == "pendulum" else 1.1 / n
	var prev: PhysicsBody3D = trolley
	for i in links:
		var last := i == links - 1
		var b := RigidBody3D.new()
		if case == "rope" and not last:
			var c := CollisionShape3D.new()
			var cap := CapsuleShape3D.new()
			cap.radius = min(0.02, seg / 3.0)   # a capsule must be at least 2 r long
			cap.height = seg
			c.shape = cap
			b.add_child(c)
			b.mass = link_mass
			b.position = Vector3(0, top_y - (i + 0.5) * seg, 0)
		else:
			b.add_child(box_shape(Vector3(0.8, 0.8, 0.8)))
			b.mass = 1500.0
			b.position = Vector3(0, top_y - i * seg - seg - 0.4, 0) if case == "rope" else Vector3(0, top_y - seg - 0.4, 0)
		root.add_child(b)
		var j := PinJoint3D.new()
		root.add_child(j)
		j.position = Vector3(0, top_y - i * seg, 0)
		j.node_a = prev.get_path()
		j.node_b = b.get_path()
		prev = b
		if last: load = b

func _physics_process(delta: float) -> bool:
	if frame == 0: build()
	frame += 1
	if trolley and case != "boxes":
		var t := frame / 60.0
		var x: float = clamp(t - 1.0, 0.0, 2.0) * 0.6    # runs 0.6 m/s from 1 s to 3 s, then stops at once
		trolley.position.x = x
		if load and t > 3.0:
			var dx := load.global_position.x - x
			if last_dx < 0.0 and dx >= 0.0: cross.append(t)
			last_dx = dx
	var now := Time.get_ticks_usec()
	if frame > 30:
		times.append((now - t_prev) / 1000.0)   # wall time of one whole tick (physics + this script, no drawing)
	t_prev = now
	if frame >= 900:
		times.sort()
		var med: float = times[times.size() / 2]
		var p95: float = times[int(times.size() * 0.95)]
		var engine := str(ProjectSettings.get_setting("physics/3d/physics_engine"))
		var per := 0.0
		if cross.size() > 2: per = (cross[-1] - cross[0]) / (cross.size() - 1)
		print(JSON.stringify({"engine": engine, "case": case, "n": n, "physics_ms_median": med, "physics_ms_p95": p95,
			"swing_period_s": per, "link_mass": link_mass, "load_y": load.global_position.y if load else 0.0}))
		quit()
	return false
