"""Invented examples for the 1035f review."""


def rect(x, y, w, d):
    return [(x, y), (x + w, y), (x + w, y + d), (x, y + d)]


def plot(title, country, kind="house", width=22, depth=10, h=10, inset=5, **kwargs):
    row = {
        "id": title,
        "kind": kind,
        "street": [(0, 0), (width, 0)],
        "building": rect(inset, depth, width - 2 * inset, h),
        "plot": rect(0, 0, width, depth + h + (12 if kind == "shop" else 4)),
        "door": (inset + 2, depth),
    }
    row.update(kwargs)
    return country, row


LOTS = [
    plot("Clinker", "NL", garage=(14, 10), shed=(2, 15), blocked=[rect(1, 15, 2, 3)], level=0.32),
    plot("Wheel tracks", "DE", surface="strips", layout="side"),
    plot("Two cars", "US", garage=(14, 10), surface="printed"),
    plot("Villa", "GB", "villa", 32, 16, inset=7, surface="gravel"),
    plot("Shared", "JP", door=(6, 10), garage=(11, 10), shared=[(16, 10)], surface="concrete"),
    plot("Farm", "DE", "farm", 28, 16, surface="sand"),
    plot(
        "Mapped",
        "GB",
        garage=(14, 10),
        drives=[
            {
                "id": "way/7",
                "line": [(17, 0), (17, 2), (14, 7), (14, 10)],
                "width": 3,
                "tags": {"surface": "gravel"},
            }
        ],
    ),
    plot("Flags", "JP", surface="slabs", layout="single"),
    plot("Front walk", "NL", depth=4, layout="walk"),
    plot("Side lane", "US", layout="side", surface="asphalt", door=(7.8, 10)),
    plot("Freight", "DE", "hall", 54, 32, 18, 8, docks=[(21, 32), (29, 32)]),
    plot("Depot", "NL", "hall", 44, 28, 12, 6, docks=[(23, 28)]),
    plot("School", "GB", "school", 37, 22, 12, 6),
    plot("Church", "DE", "church", 26, 18, 16, 7, door=(13, 18)),
    plot("Office", "US", "office", 40, 19, 12, 6),
    plot("Hospital", "JP", "hospital", 42, 20, 12, 7),
    plot("Store", "GB", "shop", 29, 10, 10, 6),
    plot("Fuel", "NL", "fuel", 33, 19, 8, 7),
]
