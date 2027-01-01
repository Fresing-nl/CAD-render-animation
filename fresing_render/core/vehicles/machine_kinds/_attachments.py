"""What hangs on an excavator's stick, by family (task 0908e): ONE list for every kind of excavator – on tracks, wheels, legs, rails. A tool that is too heavy
or too small for a size says so itself (``Tool.takes``, ``fits``), so a machine takes the whole list: ``"tool": (*ATTACHMENTS, "")``. The first name = 0891h's."""

FAMILIES = {
    "Earth and trench": ("digging", "ditch", "sorting", "cable", "grading", "trapezoid", "rock_bucket", "level_beam", "compactor", "packer_wheel", "asphalt_cutter", "trench_cutter"),
    "Rock and demolition": ("hammer", "ripper", "ripper_vibro", "cutter_drums", "cutter_head", "crusher", "screener", "screener_shafts", "shears", "pulveriser", "pulveriser_fixed", "grab_sort"),
    "Forest and green": ("grab_timber", "grab_finger", "tree_shear", "harvester", "stump_cutter", "stump_shear", "splitter", "mulcher", "flail", "mowing", "hedge", "saws"),
    "Road, pipe and cable": ("sweeper", "kerb_clamp", "vacuum", "vacuum_pipe", "ring_clamp", "pipe_hook", "pole_grab", "cable_plough"),
    "Foundations": ("auger", "drill", "drill_mast", "piler", "piler_hung"),
    "Water": ("dredge",),
    "Handling": ("forks_pins", "lift_hook", "grab_clam", "grab_peel", "magnet"),
}
ATTACHMENTS = tuple(t for f in FAMILIES.values() for t in f)
