"""Task 0852i: the title and end card pick a ground on which the logo and the words read; a chosen colour stays and
a line says when it will not do; the film's words are in the app's font, as the camera view's are."""

import functools
import os
import subprocess
import sys

import numpy as np
import pytest

from fresing_render.core import brand
from fresing_render.core import finish_layout as FL

NAVY, ORANGE, WHITE, YELLOW = "#152A50", "#E57E22", "#FFFFFF", "#FFD400"
DARK, LIGHT = brand.CARD_DARK, brand.CARD_LIGHT


def _logo(*blocks, size=(60, 200), see_through=True, ground="#FFFFFF"):
    """A logo of coloured blocks ((colour, columns) …) on a see-through (or a solid) ground, screen values 0..1."""
    a = np.zeros((size[0], size[1], 4), np.float32)
    if not see_through:
        a[..., :3], a[..., 3] = brand.hex_to_rgb(ground), 1.0
    x = 10
    for color, width in blocks:
        a[10:-10, x:x + width, :3], a[10:-10, x:x + width, 3] = brand.hex_to_rgb(color), 1.0
        x += width
    return brand.logo_look(a)


def _pick(look, color1=DARK, color2=WHITE, chosen1=False, chosen2=False):
    return brand.pick_card(color1, color2, chosen1, chosen2, look)


def test_a_dark_lettered_logo_gets_a_light_card_with_dark_words():
    card = _pick(_logo((ORANGE, 30), (NAVY, 120)))           # the report's NORDA logo
    assert (card.ground, card.text, card.logo_bad, card.text_bad) == (LIGHT, DARK, False, False)


def test_a_light_lettered_logo_keeps_the_dark_card():
    for look in (_logo((ORANGE, 30), (WHITE, 120)), _logo((YELLOW, 150)), _logo((WHITE, 150))):
        card = _pick(look)
        assert (card.ground, card.text, card.logo_bad) == (DARK, WHITE, False)


def test_without_a_logo_nothing_changes():
    assert _pick(None) == brand.Card(DARK, WHITE, False, False)


def test_a_chosen_card_colour_stays_and_says_when_the_logo_will_not_read():
    look = _logo((ORANGE, 30), (NAVY, 120))
    card = _pick(look, color1=DARK, chosen1=True)
    assert (card.ground, card.logo_bad) == (DARK, True)
    assert not _pick(look, color1=LIGHT, chosen1=True).logo_bad


def test_a_chosen_text_colour_stays_and_says_when_it_will_not_read():
    card = _pick(None, color1=LIGHT, color2="#EEEEEE", chosen1=True, chosen2=True)
    assert (card.ground, card.text, card.text_bad) == (LIGHT, "#EEEEEE", True)
    # a chosen white text: the ground that is picked is one it reads on
    assert _pick(None, color2=WHITE, chosen2=True).ground == DARK
    assert _pick(None, color2=NAVY, chosen2=True).ground == LIGHT


def test_a_logo_in_a_box_of_its_own_gets_the_ground_nearest_its_box():
    assert _pick(_logo((NAVY, 100), see_through=False, ground="#FFFFFF")).ground == LIGHT
    assert _pick(_logo((WHITE, 100), see_through=False, ground="#000000")).ground == DARK


def test_both_cards_of_the_layout_use_the_picked_colours_and_labels_keep_the_kits():
    fin = brand.Finishing(title_on=True, title="T", end_on=True, end_text="x", color1=DARK, color2=WHITE,
                          card1=LIGHT, card2=DARK)
    for part in ("TITLE", "END"):
        p = FL.picture(fin, (1920, 1080), part)
        assert p.of("rect")[0].rgb == brand.hex_to_rgb(LIGHT)
        assert p.of("text")[0].rgb == brand.hex_to_rgb(DARK)
    assert FL.bg(fin) == brand.hex_to_rgb(DARK)


def test_a_kit_remembers_that_no_colour_was_chosen():
    kit = brand.BrandKit("a", auto1=True)
    assert brand.BrandKit.from_dict(kit.to_dict()) == kit
    assert not brand.BrandKit.from_dict({"name": "old"}).auto1, "a kit saved before keeps its colours"


# ---------------------------------------------------------------------------
# inside Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import video  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _navy_png(path):
    img = bpy.data.images.new("t", 200, 60, alpha=True)
    img.colorspace_settings.is_data = True
    px = np.zeros((60, 200, 4), np.float32)
    px[10:-10, 10:160] = (*brand.hex_to_rgb(NAVY), 1.0)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw, img.file_format = str(path), "PNG"
    img.save()
    bpy.data.images.remove(img)
    return str(path)


def _settings(tmp_path):
    s = bpy.context.scene.fresing
    for name in ("brand_color1", "brand_color2", "brand_logo", "brand_font"):
        s.property_unset(name)
    s.brand_logo = _navy_png(tmp_path / "navy.png")
    a = s.animations.add()
    a.name, a.fin_end_on, a.fin_title_on = "Cards", True, True
    return s, a


def test_the_films_cards_follow_the_logo_until_a_colour_is_chosen(addon, tmp_path):
    scene = bpy.context.scene
    s, a = _settings(tmp_path)
    fin = video.finishing_for_animation(scene, a)
    assert (fin.card1, fin.card2) == (LIGHT, DARK)
    s.brand_color1 = brand.rgb_linear(DARK)
    fin = video.finishing_for_animation(scene, a)
    assert fin.card1 == DARK and video.card_colours(s).logo_bad
    assert bpy.ops.fresing.brand_auto_colors() == {"FINISHED"}
    assert not s.is_property_set("brand_color1") and video.finishing_for_animation(scene, a).card1 == LIGHT


def test_a_saved_kit_brings_back_that_no_colour_was_chosen(addon, tmp_path):
    s, _a = _settings(tmp_path)
    s.brand_name = "Norda"
    kit = video.kit_from_settings(s)
    assert kit.auto1 and kit.auto2
    s.brand_color1 = brand.rgb_linear("#FF0000")
    video.load_into_settings(s, str(tmp_path), kit)
    assert not s.is_property_set("brand_color1")
    s.brand_color1 = brand.rgb_linear("#FF0000")
    video.load_into_settings(s, str(tmp_path), video.kit_from_settings(s))
    assert s.is_property_set("brand_color1") and not s.is_property_set("brand_color2")


def fresh_process(fn):
    """Blender as a Python module draws text strips only in a process that has not been reset since (test_video.py)."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if os.environ.get("FR_FRESH_PROCESS") == "1":
            return fn(*args, **kwargs)
        done = subprocess.run([sys.executable, "-m", "pytest", f"{__file__}::{fn.__name__}", "-q", "-x",
                               "-p", "no:cacheprovider"], env=dict(os.environ, FR_FRESH_PROCESS="1"),
                              capture_output=True, text=True, cwd=os.path.dirname(HERE), timeout=600)
        assert done.returncode == 0, done.stdout[-4000:] + done.stderr[-1500:]
    return wrapper


@fresh_process
def test_the_films_words_are_in_the_apps_font(addon, tmp_path):
    frame = _navy_png(tmp_path / "frame_0001.png")
    enc = bpy.data.scenes.new("enc")
    fin = brand.Finishing(title_on=True, title="Norda", end_on=True, end_text="www.example.com", title_seconds=0.2,
                          end_seconds=0.2, watermark="DRAFT")
    video.build_sequence(enc, [frame], (640, 360), 10, fin)
    texts = [st for st in enc.sequence_editor.strips if st.type == "TEXT"]
    assert texts and all(st.font is not None and st.font.filepath.endswith("Inter.woff2") for st in texts)
