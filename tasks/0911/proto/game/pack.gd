extends SceneTree
func _init() -> void:
	var out := ""
	for a in OS.get_cmdline_user_args():
		out = a.trim_prefix("--out=")
	var p := PCKPacker.new()
	p.pck_start(out)
	for f in ["project.godot", "main.tscn", "main.gd", "machine.gd", "ride.gd", "boat.gd", "sea.gd", "kit.gd", "garage.gd", ".godot/global_script_class_cache.cfg"]:
		p.add_file("res://" + f, ProjectSettings.globalize_path("res://" + f))
	p.flush()
	quit()
