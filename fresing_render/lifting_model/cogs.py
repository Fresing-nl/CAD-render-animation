"""The centres of gravity of the 12 built-in cranes as fixed numbers (task 0807a; metres in the crane's CAD pose, as the
crane files write them): measured on the shapes the cranes had before task 0807a and kept, so that a crane drawn in more
detail keeps its load charts to the last digit (the charts' tipping limit reads them). A crane made from a user's own
numbers is still measured from its shapes (``common.group_cogs``) – unless its numbers are a class's own. Never measure
these again when a shape changes: ``tests/test_lifting_hooks.py`` compares them with the crane files."""

FIXED = {
    "AT-40": {
        "carrier": [2.681, 0.021, 1.036],
        "superstructure": [-0.461, -0.164, 2.049],
        "counterweight": [-2.9, 0.0, 2.026],
        "boom": [3.101, 0.0, 3.528],
        "hook_block": [9.984, -0.0, 2.335],
    },
    "AT-100": {
        "carrier": [3.068, 0.016, 1.124],
        "superstructure": [-0.806, -0.121, 2.235],
        "counterweight": [-3.7, -0.0, 2.425],
        "boom": [3.916, -0.0, 3.884],
        "hook_block": [11.826, -0.0, 2.482],
    },
    "AT-250": {
        "carrier": [3.746, 0.015, 1.126],
        "superstructure": [-1.063, -0.102, 2.26],
        "counterweight": [-4.4, 0.0, 2.812],
        "boom": [4.537, -0.0, 4.034],
        "hook_block": [14.03, -0.0, 2.322],
    },
    "AT-500": {
        "carrier": [3.963, 0.013, 1.103],
        "superstructure": [-1.361, -0.072, 2.283],
        "counterweight": [-5.1, 0.0, 3.426],
        "boom": [5.027, 0.0, 4.159],
        "hook_block": [15.213, -0.0, 2.151],
    },
    "CC-100": {
        "lower": [0.0, 0.0, 0.601],
        "upper": [-1.153, 0.084, 3.086],
        "counterweight": [-4.6, -0.0, 1.983],
        "boom": [9.797, -0.0, 17.508],
        "hook_block": [19.121, -0.0, 31.531],
    },
    "CC-300": {
        "lower": [0.0, -0.0, 0.742],
        "upper": [-1.464, 0.051, 4.122],
        "counterweight": [-6.2, -0.0, 2.381],
        "boom": [14.21, 0.0, 25.253],
        "hook_block": [28.367, -0.0, 47.28],
    },
    "CC-750": {
        "lower": [0.0, 0.0, 0.881],
        "upper": [-1.666, 0.033, 5.508],
        "counterweight": [-7.8, 0.0, 2.924],
        "boom": [18.945, 0.014, 33.609],
        "hook_block": [70.846, -0.0, 89.806],
        "jib": [53.636, -0.0, 79.774],
    },
    "CC-1600": {
        "lower": [-0.0, 0.0, 1.019],
        "upper": [-1.756, 0.021, 7.403],
        "counterweight": [-9.8, -0.0, 3.518],
        "boom": [24.885, 0.016, 43.972],
        "hook_block": [92.662, -0.0, 118.458],
        "jib": [70.534, 0.0, 105.177],
    },
    "KB-20": {
        "truck": [0.558, 0.011, 1.331],
        "column": [0.072, -0.0, 1.897],
        "main_boom": [1.714, -0.0, 3.608],
        "outer_boom": [4.017, 0.0, 3.684],
        "hook_block": [5.537, -0.0, 2.455],
    },
    "KB-50": {
        "truck": [1.131, 0.01, 1.314],
        "column": [0.144, 0.0, 2.02],
        "main_boom": [2.196, -0.0, 3.911],
        "outer_boom": [5.324, -0.0, 3.989],
        "hook_block": [7.22, -0.0, 2.542],
    },
    "KB-100": {
        "truck": [1.552, 0.009, 1.277],
        "column": [0.247, -0.0, 2.115],
        "main_boom": [2.676, 0.0, 4.171],
        "outer_boom": [6.624, 0.0, 4.258],
        "hook_block": [8.901, -0.0, 2.572],
    },
    "KB-200": {
        "truck": [2.046, 0.008, 1.301],
        "column": [0.387, 0.0, 2.269],
        "main_boom": [3.136, 0.0, 4.494],
        "outer_boom": [7.915, -0.0, 4.596],
        "hook_block": [10.582, -0.0, 2.652],
    },
}


def of(name: str) -> dict:
    """A copy of a class's centres of gravity."""
    return {k: (list(v) if isinstance(v, (list, tuple)) else v) for k, v in FIXED[name].items()}
