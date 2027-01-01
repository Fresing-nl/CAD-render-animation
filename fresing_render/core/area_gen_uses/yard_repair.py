"""Blocked hulls with 2 m access for stands, tools at workshop. Keep out bulk cargo."""

LABEL = "Boat repair"
ORDER = 5
HALL = "machine"
SURFACE = "concrete"
FENCE = "mesh"
GATE = 8
MAST = 8
ZONES = "hull hull stock stock"
STOCK = "drums_loose crate_open mesh_box trestles gearbox motor skid valve tarp_heap"
WALL = "welder tool_chest gas_cage bench"
EDGE = "hose_coil rope_coil tyres weeds"
TRAFFIC = "van telehandler scissor"
TAGS = ("boatyard", "boat repair", "boat storage", "jachtwerf")
