"""Where the finishing goes in a picture (task 0514, user tests V4) – no Blender.

ONE description of what the finished video shows on top of the rendered picture: the title card, the end card, the
logo in its corner, a caption and the labels. ``blender/video.py`` turns it into sequencer strips for the MP4,
``blender/finish_view.py`` draws the same items over the 3D view's camera view, so the two cannot drift apart.

Coordinates are pixels of the picture, x from the left, y from the BOTTOM (as Blender's sequencer and the 3D view's
pixel drawing count them). A text's (x, y) is the middle of the text (``anchor`` "CENTER") or its left end at the
middle line ("LEFT")."""

from __future__ import annotations

from dataclasses import dataclass, field

from . import brand
from . import callouts as C

TITLE_LINES = ((0.09, 0.56), (0.045, 0.40))     # (size as a part of the height, y 0..1 from the bottom): title, sub
TEXT_WRAP = 0.85                                 # a card's text wraps at this part of the width
END_LOGO_SHARE = 0.35                            # the end card's logo: this part of the picture
END_TEXT = (0.04, 0.34, 0.5)                    # the contact line: size; y under a logo, y without a logo
CAPTION = (0.05, 0.09, 0.9)                      # caption: size, y, wrap
CAPTION_BOX = (0.0, 0.0, 0.0, 0.45)              # its box (RGBA)
CAPTION_MARGIN = 0.012                           # its box's margin, a part of the picture width
LABEL_BOX_ALPHA = 0.88


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float
    rgb: tuple
    alpha: float = 1.0
    kind: str = "rect"


@dataclass
class Text:
    text: str
    x: float
    y: float
    px: int
    rgb: tuple
    alpha: float = 1.0
    anchor: str = "CENTER"            # CENTER / LEFT
    wrap: float = 0.0                 # wrap width as a part of the picture width (0: one line)
    box: tuple | None = None          # RGBA of a box behind the text (None: no box)
    margin: float = 0.0               # the box's margin in pixels
    shadow: bool = False
    line_space: float = 0.0           # several lines: one every this many pixels (0: Blender's own)
    kind: str = "text"


@dataclass
class Image:
    path: str
    x: float
    y: float
    w: float
    h: float
    alpha: float = 1.0
    kind: str = "image"


@dataclass
class Line:
    p0: tuple
    p1: tuple
    rgb: tuple
    alpha: float
    width: float
    dot: float
    kind: str = "line"


@dataclass
class Picture:
    """What the finishing puts on one picture, bottom to top."""
    size: tuple
    items: list = field(default_factory=list)

    def of(self, kind: str) -> list:
        return [i for i in self.items if i.kind == kind]


def fg(fin: brand.Finishing) -> tuple:
    return brand.hex_to_rgb(fin.color2, brand.DEFAULT_COLOR_2)


def bg(fin: brand.Finishing) -> tuple:
    return brand.hex_to_rgb(fin.color1)


def card_fg(fin: brand.Finishing) -> tuple:
    return brand.hex_to_rgb(fin.card2 or fin.color2, brand.DEFAULT_COLOR_2)


def card_bg(fin: brand.Finishing) -> tuple:
    return brand.hex_to_rgb(fin.card1 or fin.color1)


def title_lines(fin: brand.Finishing) -> list[tuple[str, float, float]]:
    """[(text, size factor of the height, y 0..1 from the bottom)] of the title card."""
    return [(fin.title, *TITLE_LINES[0]), (fin.subtitle, *TITLE_LINES[1])]


def end_logo_box(width: int, height: int, logo_w: int, logo_h: int) -> tuple[int, int, int, int]:
    """The end card's logo: above the middle, the contact line under it."""
    box = brand.fit_logo(width, height, logo_w, logo_h, END_LOGO_SHARE)
    return box[0], int(height * 0.5), box[2], min(box[3], int(height * END_LOGO_SHARE))


def end_lines(fin: brand.Finishing) -> list[tuple[str, float, float]]:
    return [(fin.end_text, END_TEXT[0], END_TEXT[1] if fin.logo_file else END_TEXT[2])]


def _card_texts(fin, size, lines) -> list:
    width, height = size
    out = []
    for text, factor, y in lines:
        if text:
            out.append(Text(text, 0.5 * width, y * height, brand.card_font_size(height, factor), card_fg(fin),
                            wrap=TEXT_WRAP))
    return out


def title_card(fin: brand.Finishing, size) -> list:
    width, height = size
    return [Rect(0, 0, width, height, card_bg(fin))] + _card_texts(fin, size, title_lines(fin))


def end_card(fin: brand.Finishing, size, logo_wh=None) -> list:
    width, height = size
    out = [Rect(0, 0, width, height, card_bg(fin))]
    if fin.logo_file and logo_wh:
        out.append(Image(fin.logo_file, *end_logo_box(width, height, *logo_wh)))
    return out + _card_texts(fin, size, end_lines(fin))


def logo(fin: brand.Finishing, size, logo_wh) -> Image | None:
    """The logo in its corner of the film (None: no logo, or no picture size known)."""
    if not fin.logo_on or not logo_wh:
        return None
    return Image(fin.logo_file, *brand.logo_box(fin.logo_corner, size[0], size[1], *logo_wh, fin.logo_size))


def caption(text: str, size, alpha: float = 1.0) -> Text:
    width, height = size
    return Text(text, 0.5 * width, CAPTION[1] * height, brand.card_font_size(height, CAPTION[0]), (1.0, 1.0, 1.0),
                alpha, wrap=CAPTION[2], box=CAPTION_BOX, margin=CAPTION_MARGIN * width, shadow=True)


def label_line_width(height: int) -> float:
    return max(1.5, height * 0.0028)


def labels(fin: brand.Finishing, size, draws) -> list:
    """The labels' lines (an edge, then the line), then their boxes with text – as the MP4 draws them."""
    width, height = size
    box_rgb, text_rgb = bg(fin), fg(fin)
    px = fin.label_px or C.font_px(height, "MEDIUM")
    lw = label_line_width(height)
    shown = [d for d in draws if d.alpha > 0.001]
    out: list = []
    for d in shown:
        out.append(Line(d.anchor, C.nearest_edge_point(d.box, d.anchor), box_rgb, d.alpha, lw * 2.2, lw * 2.6))
    for d in shown:
        out.append(Line(d.anchor, C.nearest_edge_point(d.box, d.anchor), text_rgb, d.alpha, lw, lw * 1.7))
    for d in shown:
        many = "\n" in d.text
        out.append(Text(d.text, (d.box.x + 0.45 * px) if many else d.box.cx, d.box.cy, px, text_rgb, d.alpha,
                        anchor="LEFT" if many else "CENTER", box=(*box_rgb, LABEL_BOX_ALPHA), margin=0.45 * px,
                        line_space=label_line_space(px) if many else 0.0))
    return out


LINE_SPACE = 1.25          # a label of several lines: the step from line to line, in font heights (blender/callouts.py)


def label_line_space(px: int) -> float:
    return LINE_SPACE * px


def picture(fin: brand.Finishing, size, part: str = "BODY", draws=(), caption_text: str = "",
            caption_alpha: float = 1.0, logo_wh=None, lift=()) -> Picture:
    """What the finished video shows on top of one picture. ``part``: TITLE (the title card), END (the end card) or
    BODY (the film: labels ``draws``, a caption, the logo,
    ``lift`` = the items of the cranes' shares, ``core/lift_overlay.py``). Nothing of what is switched off."""
    p = Picture(tuple(size))
    if part == "TITLE":
        if fin.title_on:
            p.items += title_card(fin, size)
        return p
    if part == "END":
        if fin.end_on:
            p.items += end_card(fin, size, logo_wh)
        return p
    if draws:
        p.items += labels(fin, size, draws)
    p.items += lift
    if caption_text:
        p.items.append(caption(caption_text, size, caption_alpha))
    lg = logo(fin, size, logo_wh)
    if lg is not None:
        p.items.append(lg)
    return p


def caption_at(captions, frame: int) -> tuple[str, float]:
    """(text, 1.0) of the caption on frame ``frame`` of the finished video ('' when none). ``captions``: Plan.captions."""
    for cap in captions:
        if cap.start <= frame <= cap.end:
            return cap.text, 1.0
    return "", 0.0
