"""Task 0514 (no Blender): one description of the finishing for the MP4 and the camera view; the e-mail clip's numbers."""

from fresing_render.core import brand
from fresing_render.core import callouts as C
from fresing_render.core import email_clip as EC
from fresing_render.core import finish_layout as FL

SIZE = (1920, 1080)


def _fin(**kw):
    base = dict(logo_corner="BR", logo_file="/x/logo.png", logo_size=0.12, title_on=True, title="Crane 40",
                subtitle="Version 2", end_on=True, end_text="sales@example.com", color1="#102030", color2="#FFFFFF")
    base.update(kw)
    return brand.Finishing(**base)


def test_the_title_card_covers_the_picture_in_the_brand_colour():
    p = FL.picture(_fin(), SIZE, "TITLE")
    rect = p.of("rect")[0]
    assert (rect.x, rect.y, rect.w, rect.h) == (0, 0, 1920, 1080)
    assert rect.rgb == brand.hex_to_rgb("#102030")
    texts = p.of("text")
    assert [t.text for t in texts] == ["Crane 40", "Version 2"]
    assert texts[0].px == brand.card_font_size(1080, 0.09) and texts[0].y == 0.56 * 1080
    assert texts[0].x == 960 and texts[1].px < texts[0].px


def test_the_end_card_has_the_logo_above_the_contact_line():
    p = FL.picture(_fin(), SIZE, "END", logo_wh=(800, 200))
    img = p.of("image")[0]
    assert (img.x, img.y, img.w, img.h) == FL.end_logo_box(1920, 1080, 800, 200)
    assert img.y == 540, "the logo sits above the middle"
    line = p.of("text")[0]
    assert line.text == "sales@example.com" and line.y == 0.34 * 1080 < img.y
    no_logo = FL.picture(_fin(logo_file=""), SIZE, "END")
    assert not no_logo.of("image") and no_logo.of("text")[0].y == 0.5 * 1080


def test_the_logo_in_its_corner_is_the_videos_box():
    p = FL.picture(_fin(), SIZE, "BODY", logo_wh=(800, 200))
    img = p.of("image")[0]
    assert (img.x, img.y, img.w, img.h) == brand.logo_box("BR", 1920, 1080, 800, 200, 0.12)


def test_nothing_that_is_switched_off():
    fin = _fin(logo_corner="NONE", title_on=False, end_on=False)
    assert not FL.picture(fin, SIZE, "TITLE").items
    assert not FL.picture(fin, SIZE, "END", logo_wh=(800, 200)).items
    assert not FL.picture(fin, SIZE, "BODY", logo_wh=(800, 200)).items
    assert not FL.picture(_fin(logo_file=""), SIZE, "BODY", logo_wh=(800, 200)).items, "no logo picture: no logo"


def test_labels_lines_then_boxes_with_text_as_the_video():
    d = C.LabelDraw("Boom", (500.0, 400.0), C.Box(700.0, 600.0, 120.0, 40.0), 1.0)
    faded = C.LabelDraw("Hidden", (100.0, 100.0), C.Box(10.0, 10.0, 50.0, 20.0), 0.0)
    p = FL.picture(_fin(label_px=36), SIZE, "BODY", draws=[d, faded])
    lines, texts = p.of("line"), p.of("text")
    assert len(lines) == 2 and len(texts) == 1, "a faded-out label is not drawn"
    assert lines[0].width > lines[1].width, "the edge under the line"
    assert lines[0].p1 == (760.0, 620.0), "the line ends in the middle of the box"
    t = texts[0]
    assert (t.x, t.y, t.px, t.anchor) == (760.0, 620.0, 36, "CENTER")
    assert t.box[:3] == brand.hex_to_rgb("#102030") and t.box[3] == FL.LABEL_BOX_ALPHA
    many = C.LabelDraw("Boom\n12 m", (500.0, 400.0), C.Box(700.0, 600.0, 120.0, 80.0), 1.0)
    t2 = FL.picture(_fin(label_px=36), SIZE, "BODY", draws=[many]).of("text")[0]
    assert t2.anchor == "LEFT" and t2.x == 700.0 + 0.45 * 36 and t2.line_space == FL.LINE_SPACE * 36


def test_a_caption_on_its_frames():
    caps = [brand.Caption("Boom up", 10, 40)]
    assert FL.caption_at(caps, 9) == ("", 0.0)
    assert FL.caption_at(caps, 10)[0] == "Boom up" and FL.caption_at(caps, 40)[0] == "Boom up"
    c = FL.picture(_fin(), SIZE, "BODY", caption_text="Boom up").of("text")[0]
    assert c.box == FL.CAPTION_BOX and c.y == FL.CAPTION[1] * 1080 and c.shadow


def test_the_email_clip_says_its_size_and_fits_in_a_mail():
    total = EC.total_seconds()
    assert total == EC.TITLE_SECONDS + 5.0 + EC.END_SECONDS
    mb = EC.megabytes(total)
    assert 2.0 < mb <= EC.LIMIT_MB
    assert EC.size_words(total).startswith(f"about {mb:.1f} MB") and "fits" in EC.size_words(total)
    assert "more than" in EC.size_words(60.0)


def test_the_email_clip_takes_the_films_first_seconds():
    assert EC.piece(12.0) == (0.0, 5.0)
    assert EC.piece(5.0) is None and EC.piece(3.0) is None
    assert EC.camera_moves([("CAMERA", True, 2.0)])
    assert not EC.camera_moves([("CAMERA", True, 6.0), ("CAMERA", False, 0.0), ("JOINT", True, 0.0)])
