class_name Garage
extends CanvasLayer
# B: put your own truck and trailer together, or let chance do it (N). M: chance for the traffic.

var game
var kit := Kit.new()
var own := {}                            # ride -> [[design, choices, cab colour, body colour], …]
var ride := ""
var box: VBoxContainer
var frame: PanelContainer
var chance := RandomNumberGenerator.new()
var said := ""
const FIRST := {"truck": [["truck_long_square", "b01712"], ["semi_curtain_long", "e6e6e2"]], "site": [["truck_site", "e0820c"], ["semi_tipper_box", "7b8084"]], "low": [["truck_electric", "2a6a92"], ["semi_low_ramps", "b0241c"]]}

func ready_with(folder: String) -> bool:
	if not kit.open(folder):
		return false
	chance.randomize()
	for r in FIRST:
		own[r] = []
		for q in FIRST[r]:
			if kit.designs.has(q[0]):
				own[r].append([q[0], kit.usual(q[0]), Color(q[1]), Color(q[1])])
	frame = PanelContainer.new()
	frame.anchor_left = 1; frame.anchor_right = 1; frame.anchor_bottom = 1
	frame.offset_left = -470; frame.offset_right = -10; frame.offset_top = 10; frame.offset_bottom = -10
	var look := StyleBoxFlat.new()
	look.bg_color = Color(.07, .08, .09, .88)
	look.set_corner_radius_all(6)
	look.set_content_margin_all(12)
	frame.add_theme_stylebox_override("panel", look)
	var roll := ScrollContainer.new()
	roll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	frame.add_child(roll)
	box = VBoxContainer.new()
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	roll.add_child(box)
	add_child(frame)
	frame.visible = false
	return true

func shown() -> bool:
	return frame != null and frame.visible

func show_for(r: String) -> void:
	if not own.has(r):
		game.words = "Tab to a truck first: it can be put together here"
		return
	ride = r
	frame.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	apply()

func hide_it() -> void:
	frame.visible = false

func random(r: String) -> void:
	if not own.has(r):
		game.words = "Tab to a truck first: N makes it another one"
		return
	own[r] = kit.any(chance)
	put_on(r)
	if shown():
		ride = r
		draw()

func put_on(r: String) -> float:                       # builds it where the old one stood; -> how long that took
	var t := Time.get_ticks_usec()
	var q: Ride = game.rides[r]
	q.clear()
	for v in own[r]:
		var two := kit.build(v[0], v[1], v[2], v[3])
		q.take(two[0], two[1])
	q.put(q.x, q.y, q.a)
	return (Time.get_ticks_usec() - t) / 1000.0

func apply() -> void:
	put_on(ride)
	draw()

func title(d: String) -> String:
	return kit.designs[d].title

func line(what: String, value: String, step: Callable, tint = null) -> void:
	var h := HBoxContainer.new()
	var l := Label.new()
	l.text = what
	l.custom_minimum_size.x = 160
	l.add_theme_color_override("font_color", Color(.7, .73, .76))
	h.add_child(l)
	for way in [-1, 1]:
		var b := Button.new()
		b.text = " < " if way < 0 else " > "
		b.focus_mode = Control.FOCUS_NONE
		b.pressed.connect(func(): step.call(way))
		h.add_child(b)
		if way < 0:
			if tint != null:
				var c := ColorRect.new()
				c.color = tint
				c.custom_minimum_size = Vector2(22, 22)
				c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
				h.add_child(c)
			var v := Label.new()
			v.text = value
			v.clip_text = true
			v.tooltip_text = value
			v.mouse_filter = Control.MOUSE_FILTER_PASS
			v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			v.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			h.add_child(v)
	box.add_child(h)

func head(t: String) -> void:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", 19)
	box.add_child(l)

func button(t: String, what: Callable) -> void:
	var b := Button.new()
	b.text = t
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(what)
	box.add_child(b)

func draw() -> void:
	for c in box.get_children():
		box.remove_child(c)
		c.queue_free()
	button("Random truck  (N)", func(): random(ride))
	button("Random traffic  (M)", func(): game.random_traffic())
	for i in own[ride].size():
		var v: Array = own[ride][i]
		head("Truck" if i == 0 else "Trailer")
		line("Which", title(v[0]), func(way): other(i, way))
		if i == 0:
			line("Cab colour", tint_name(v[2]), func(way): tint(i, 2, way), v[2])
		if i > 0 or v[1].get("body", "tractor") != "tractor":
			line("Body colour" if i == 0 else "Colour", tint_name(v[3]), func(way): tint(i, 3, way), v[3])
		for f in kit.designs[v[0]].fields:
			line(f.title, word(f, v[1][f.id]), func(way): choose(i, f, way))
	if own[ride].size() < 2 and own[ride][0][1].get("body", "tractor") == "tractor":
		button("Put a trailer behind it", func(): with_trailer())
	elif own[ride].size() > 1:
		button("Without a trailer", func(): own[ride].pop_back(); apply())
	var l := Label.new()
	l.text = (said + "\n" if said else "") + "B: close and drive"
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_color_override("font_color", Color(.95, .8, .4) if said else Color(.7, .73, .76))
	box.add_child(l)

func word(f: Dictionary, o) -> String:
	for q in f.options:
		if Kit.same(q[0], o):
			return q[1]
	return str(o)

func other(i: int, way: int) -> void:
	var all: Array = kit.trucks if i == 0 else kit.trailers
	var v: Array = own[ride][i]
	var d: String = all[posmod(all.find(v[0]) + way, all.size())]
	var c := kit.usual(d)
	for f in kit.designs[d].fields:                       # keeps what the other one has too
		for o in f.options:
			if v[1].has(f.id) and Kit.same(o[0], v[1][f.id]):
				c[f.id] = o[0]
	kit.settle(d, c)
	own[ride][i] = [d, c, v[2], v[3]]
	said = ""
	bodies(i)
	apply()

func choose(i: int, f: Dictionary, way: int) -> void:
	var v: Array = own[ride][i]
	var at := 0
	for k in f.options.size():
		if Kit.same(f.options[k][0], v[1][f.id]):
			at = k
	v[1][f.id] = f.options[posmod(at + way, f.options.size())][0]
	var gave := kit.settle(v[0], v[1], f.id)
	said = ""
	for g in kit.designs[v[0]].fields:
		if g.id in gave:
			said += "%s is now \"%s\": the other did not go with it. " % [g.title, word(g, v[1][g.id])]
	bodies(i)
	apply()

func bodies(i: int) -> void:                            # a truck with a body of its own pulls no semi-trailer
	if i == 0 and own[ride][0][1].get("body", "tractor") != "tractor" and own[ride].size() > 1:
		own[ride].pop_back()

func with_trailer() -> void:
	var c: Color = Color("e6e6e2")
	own[ride].append([kit.trailers[0], kit.usual(kit.trailers[0]), c, c])
	apply()

func tint_name(c: Color) -> String:
	for p in Kit.PAINTS:
		if Color(p[1]).is_equal_approx(c):
			return p[0]
	return "Own"

func tint(i: int, what: int, way: int) -> void:
	var at := -1
	for k in Kit.PAINTS.size():
		if Color(Kit.PAINTS[k][1]).is_equal_approx(own[ride][i][what]):
			at = k
	own[ride][i][what] = Color(Kit.PAINTS[posmod(at + way, Kit.PAINTS.size())][1])
	if i > 0:
		own[ride][i][2] = own[ride][i][3]
	apply()

func fleet(n: int) -> Array:                            # n kinds of vehicles drawn at random, ready for the traffic: [[[numbers, [near, further, far]], …], …]
	var out := []
	for i in n:
		var one := []
		for v in kit.any(chance):
			var w := kit.whole(v[0], v[1])
			var solid := kit.skin(v[2], v[3])
			one.append([w[0], [kit.mesh(w[1], solid), kit.mesh(kit.fewer(w[1], .35), solid), kit.mesh(w[2], solid)], solid])
		out.append(one)
	return out
