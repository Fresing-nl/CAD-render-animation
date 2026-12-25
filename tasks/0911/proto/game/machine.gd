# Study 0911: a machine from its .glb (rigid pieces) + its machine file (.json): joints, aims (cylinders), links (chains, hoses: stretched
# between two points), wheels. Works out every piece from the functions' values each time - no clips.   Fresing (x, y, z) = Godot (x, z, -y).
class_name Machine
extends Node3D

const LOOKS := {"chain": [Color(.10, .10, .10), .5, .6], "chrome": [Color(.62, .63, .65), .15, 1.0], "hose": [Color(.03, .03, .03), .7, 0.0]}
var info := {}
var n := {}                      # name -> node
var rest := {}                   # name -> its place in the model
var value := {}                  # function -> value
var bars := []

static func v3(a) -> Vector3:
	return Vector3(a[0], a[2], -a[1])

func setup(root: Node3D, d: Dictionary) -> void:
	info = d
	add_child(root)
	var todo := [root]
	while todo:
		var x: Node = todo.pop_back()
		n[String(x.name)] = x
		if x is Node3D:
			rest[String(x.name)] = x.transform
		todo.append_array(x.get_children())
	for f in d.functions:
		value[f.id] = 0.0
	for l in d.links:
		var m := MeshInstance3D.new()
		var b := BoxMesh.new()
		b.size = Vector3(l.width, 1.0, l.deep)
		var k := StandardMaterial3D.new()
		k.albedo_color = LOOKS[l.look][0]
		k.roughness = LOOKS[l.look][1]
		k.metallic = LOOKS[l.look][2]
		b.material = k
		m.mesh = b
		add_child(m)
		bars.append(m)
	pose()

func at(p: Dictionary) -> Vector3:                          # a point fixed to a piece, in the machine's own space
	var x: Node3D = n[p.node]
	return global_transform.affine_inverse() * (x.global_transform * v3(p.at))

func pose() -> void:
	for j in info.joints:
		var v := 0.0
		for f in j.from:
			v += value[f] * j.from[f]
		var a := v3(j.axis).normalized()
		var t: Transform3D = rest[j.node]
		if j.kind == "slide":
			t.origin += a * v
		else:
			t.basis = Basis(a, deg_to_rad(v)) * t.basis
		n[j.node].transform = t
	for c in info.aims:                                       # a cylinder: the barrel looks at the eye, the rod sits on it
		var node: Node3D = n[c.node]
		var barrel: Node3D = n[c.get("from", c.node)]
		var eye := at(c.get("to", c.get("follow")))
		var foot := global_transform.affine_inverse() * barrel.global_position
		var q := Quaternion(v3(c.rest).normalized(), (eye - foot).normalized())
		node.transform = Transform3D(Basis(q), eye if c.has("follow") else rest[c.node].origin)
	for i in bars.size():
		var a := at(info.links[i].a)
		var b := at(info.links[i].b)
		var y := b - a
		var side := (Vector3.BACK - y.normalized() * Vector3.BACK.dot(y.normalized())).normalized()
		bars[i].transform = Transform3D(Basis(side.cross(-y.normalized()).normalized() * -1.0, y, side).orthonormalized().scaled_local(Vector3(1, y.length(), 1)), (a + b) / 2)
