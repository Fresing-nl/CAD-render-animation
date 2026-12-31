"""Sample visible exterior edges from photographs. Atlas uses the same licence per photo."""

import json

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from make import V, Z
from measure import HERE, build, evaluate

# Part, reference length for % error. Ignore attachments missing on donor examples.
checks = {
    "radio": (("Case",), 124),
    "gloves": (("Gauntlet", "Inset thumb"), 260),
    "bag": (("Barrel", "End panel"), 470),
    "bike": (("Tyre",), 700),
    "grill": (("Lid", "Bowl"), 570),
    "chair": (("Back", "Board", "Rail", "Leaf", "Foot", "Shoe"), 790),
}


def project(geo, size, eye, target, centre, scale):
    # A long lens avoids inventing focal length from cropped source images.
    d = V(eye).normalized()
    right = Z.cross(d).normalized()
    up = d.cross(right)
    view = np.array([right, -up]).T * scale
    mask = Image.new("L", size)
    draw = ImageDraw.Draw(mask)
    for v, f in geo:
        xy = ((v - target) @ view + centre).round().astype(int).tolist()
        for a, b, c in f:
            draw.polygon((tuple(xy[a]), tuple(xy[b]), tuple(xy[c])), 255)
    # Edge pixels on the projected surface
    return np.array(mask) > np.array(mask.filter(ImageFilter.MinFilter(3)))


def check(name, index, geo, setup):
    eye, target, centre, scale, points = setup
    photo = Image.open(HERE / f"{name}{index}.jpg").convert("RGB")
    edge = project(geo, photo.size, eye, target, centre, scale)
    samples = []
    for p, q in zip(points, points[1:]):
        if [0, 0] in (p, q):
            continue
        samples.extend(np.linspace(p, q, int(np.linalg.norm(np.subtract(p, q))) + 2))
    xy = np.argwhere(edge)[:, ::-1]
    worst = 0
    for block in np.array_split(samples, 32):
        ds = ((block[:, None] - xy) ** 2).sum(axis=2)
        i = ds.min(axis=1).argmax()
        j = ds[i].argmin()
        if ds[i, j] > worst:
            worst = ds[i, j]
            pair = (tuple(block[i]), tuple(xy[j]))
    err = worst**0.5 / scale
    out = Image.blend(photo, Image.new("RGB", photo.size, "#162638"), 0.34)
    out.paste("#4ffff5", mask=Image.fromarray(edge).filter(ImageFilter.MaxFilter(3)))
    draw = ImageDraw.Draw(out)
    for p, q in zip(points, points[1:]):
        if [0, 0] not in (p, q):
            draw.line([tuple(p), tuple(q)], "#ffb136", 2)
    draw.line(pair, "#ff315b", 4)
    for x, y in pair:
        draw.ellipse((x - 4, y - 4, x + 4, y + 4), "#ff315b", "white")
    # Beside the original at its native aspect ratio
    pair_image = Image.new("RGB", (photo.width * 2, photo.height))
    pair_image.paste(photo)
    pair_image.paste(out, (photo.width, 0))
    pair_image.save(HERE / f"{name}-trace{index}.jpg", quality=78, optimize=True)
    return round(err, 1), round(err / checks[name][1] * 100, 1)


def run():
    traces = json.loads((HERE / "traces.json").read_text())
    lines = [
        "# Where the outlines differ",
        "",
        "Left is the original. On the right, orange follows the photographed edge and turquoise follows the Blender mesh. The red line marks the largest measured gap on the traced sections. Each overlay keeps the licence of its photograph.",
        "",
        "I estimated the direction and scale of each camera by eye and used parallel projection. I traced visible edges by hand, omitting hidden sections. At intervals of one photo pixel or less I measured the distance to the nearest projected boundary of the selected part. The biggest of those distances divided by pixels per mm gives the gap. Percentages use the stated reference length.",
        "",
        "These are one-way comparisons to different examples. Perspective, pose, differences in design and tracing uncertainty all contribute. The scale is approximate. The separate dimension check measures the actual mesh against the published sizes.",
        "",
    ]
    notices = (HERE.parents[2] / "THIRD-PARTY-NOTICES.md").read_text().splitlines()
    for name, cameras in traces.items():
        build(name)
        keys, ref = checks[name]
        geometry = [(v, f) for k, v, f in evaluate() if k in keys]
        lines.extend(
            [
                f"## {name.title()}",
                "",
                f"Compared {', '.join(keys).lower()} against a reference length of {ref} mm.",
                "",
            ]
        )
        for i, setup in enumerate(cameras, 1):
            geo = geometry
            if name == "gloves":
                geo = geo[:2] if i < 3 else geo[2:]
            gap, pct = check(name, i, geo, setup)
            print(name, i, gap, pct, flush=True)
            credit = next(s[2:] for s in notices if s.startswith(f"- [{name}{i}]"))
            lines.extend(
                [
                    f"**View {i}** · {gap} mm · {pct}% · {setup[3]} px/mm",
                    "",
                    f"![{name} overlay {i}]({name}-trace{i}.jpg)",
                    "",
                    credit,
                    "",
                ]
            )
    (HERE / "checks.md").write_text("\n".join(lines))


if __name__ == "__main__":
    run()
