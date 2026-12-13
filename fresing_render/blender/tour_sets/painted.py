"""Test tour set "painted": Painted, bare and partly painted – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, LOOK, _camera, _check, _look, _shot, _surround, stop, tour_set


@tour_set("painted", "Painted, bare and partly painted", "test_painted.step", added="0.2.305", changed="0.2.305",
          order=560)
def build_painted(b: Build):
    """Task 0340: the invented model written the way Inventor writes paint, imported with the import settings'
    defaults (Keep CAD paint): painted parts come in painted, bare ones as their material, partly painted ones with
    exactly their painted faces painted."""
    _look("PRODUCT")
    _surround(b, "ASSEMBLY")
    _camera(b, "ISO", "Tour view")
    _shot(b, "@painted")


def _check_painted(scene):
    from .. import build, import_settings
    groups: dict = {}
    for o in build.iter_parts(scene):
        groups.setdefault(o.get(build.PROP_NAME), []).append(o.get(build.PROP_GROUP))
    _check(groups.get("BRACKET WHOLE") == ["Colour #DD7100"], f"painted as a whole: {groups.get('BRACKET WHOLE')}")
    _check(groups.get("BRACKET HALF") == ["S355J2"], f"partly painted: {groups.get('BRACKET HALF')}")
    _check(sorted(groups.get("BRACKET BARE", [])) == ["Colour #2E5B8A", "S355J2"],
           f"bare, and its copy painted in the assembly: {groups.get('BRACKET BARE')}")
    _check(groups.get("COVER GREY") == ["Colour #CBD0CC"], f"the grey paint: {groups.get('COVER GREY')}")
    root = build.model_roots(scene)[0]
    st = import_settings.settings(root)
    _check(st is not None, "the model has no import settings")
    paint = sum(1 for r in st.rows if r.choice == "PAINT")
    bare = sum(1 for r in st.rows if r.choice == "MATERIAL")
    painted_parts = sum(1 for gs in groups.values() for g in gs if g.startswith("Colour #"))
    return f"{len(st.rows)} colours ({paint} paint, {bare} material), {painted_parts} painted parts"


stop("painted", LOOK, "painted", "Painted, bare, partly painted",
     "An invented model written the way Inventor writes paint. Orange: a bracket painted as a whole, one painted on "
     "every face, and one with only its flat faces painted – its round boss stays bare steel; the orange bracket at "
     "the back has a bare machined bore. The blue bracket is the bare one's copy painted in the assembly, the flat "
     "cover is a light grey paint (RAL 7035) and the pin is bare stainless. Import STEP… shows these colours as rows "
     "in Import settings, each Paint or Material, before the file is read.",
     where="1 Import: Import STEP… → Import settings; 3 Looks: the Colour groups", since="0.2.305",
     check=_check_painted, order=340)
