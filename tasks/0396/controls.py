"""Study 0396 C: every wave control – plain word, tooltip, Simple or More, its range, and who else must follow it.

    python3 tasks/0396/controls.py      -> results/controls.json

``follow``: VM = vessel motion (0085), VW = Vessel at work (0154), CB = cables into the sea (0374, 0081),
WEB = the 3D page, PHY = 0312's floaters / vessels (later). ``rebake`` = the FFT detail tiles are baked again
(seconds); "-" = only numbers change (no bake).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

C = [
    # (key, label, tooltip, Simple/More, range / default, follow, rebake)
    ("type", "Ocean type", "Sets the waves, swell, water depth and the water's colour of one kind of sea in one click "
     "(North Sea, Atlantic swell, harbour …). Change any number below afterwards; the type then shows 'changed'.",
     "Simple", "11 types + My / Department / Company presets", "VM VW CB WEB PHY", "yes"),
    ("sea_state", "How rough", "One slider for the whole sea: Beaufort 0–12. Beside it the same sea as a sea state "
     "number (WMO 0–9) and as wave height + period – type into any of the three and the others follow.",
     "Simple", "Beaufort 0–12 · sea state 0–9 · Hs + Tp", "VM VW CB WEB PHY", "yes"),
    ("from", "Waves come from", "Where the waves come from (compass, or 'on the bow', 'from the side'). The wind sea "
     "and swell 1 keep their angle to each other.", "Simple", "0–360°, or relative to the bow", "VM VW WEB PHY",
     "yes (tiles turn: no – the tiles are turned in the shader, no bake)"),
    ("swell", "Swell", "Long, smooth waves from a storm far away that run under the wind's waves. Height and where "
     "they come from; their period is under More.", "Simple", "0–6 m, 0–360°", "VM VW WEB PHY", "-"),
    ("moving", "Moving waves", "(today's) The waves move in animations; off: the same sea in every frame.", "Simple",
     "on", "VM WEB", "-"),
    ("foam", "Foam", "(today's) White caps on the crests; how many follows the wind.", "Simple", "on", "WEB", "-"),
    ("clarity", "Water clarity", "(today's, 0081) How far you see through the water; the type sets a usual value.",
     "Simple", "2–40 m", "CB WEB", "-"),
    ("hs", "Wave height (Hs)", "The significant wave height: the mean of the highest third of the waves, the number "
     "weather forecasts and vessel limits use. Single waves are up to about twice this.", "More", "0–15 m",
     "VM VW CB WEB PHY", "yes"),
    ("tp", "Wave period (Tp)", "Seconds between the biggest waves (the spectrum's peak). Long periods = long, fast, "
     "smooth waves; short = choppy. Shows the wavelength beside it (in deep water L = 1.56 Tp²).", "More",
     "1–25 s (warns above the breaking steepness 1/15)", "VM VW CB WEB PHY", "yes"),
    ("fetch", "Fetch", "How far the wind has blown over open water. Only with 'How rough' from the wind: a short fetch "
     "gives lower, shorter waves.", "More", "1–1000 km, default 100", "VM WEB", "yes"),
    ("gamma", "Wave groups", "How much the waves come in sets: 1 = an even, mixed sea (Pierson–Moskowitz), 3.3 = the "
     "North Sea (JONSWAP), 7 = clear sets of big waves with quieter waves between.", "More",
     "1–7 (JONSWAP γ), default from the wind", "VM WEB PHY", "yes"),
    ("spread", "Crest length", "Short, confused crests running every way (harbour, a sea after a wind shift) … long "
     "parallel crests (an ocean swell).", "More", "cos-2s s = 2 … 75; default 10 wind sea, 60 swell",
     "VM WEB PHY", "yes"),
    ("seed", "Another sea", "The same kind of sea with other waves (a new random draw). Same number = the same sea "
     "every time.", "More", "integer", "VM VW CB WEB PHY", "yes"),
    ("bigger_wave", "One bigger wave", "Adds one wave about 1.5–2.2 x Hs at a time and place you pick (a 'focused "
     "wave group'). At sea a wave over 2 x Hs comes about once in 3,000 waves – this one is placed by you, not by "
     "chance.", "More", "off; height 1.5–2.2 x Hs, time, place", "VM WEB PHY", "- (sines)"),
    ("swell_period", "Swell period", "Seconds between the swell's crests: 8 s a young swell, 12–16 s an ocean swell "
     "from a far storm.", "More", "6–20 s", "VM WEB PHY", "-"),
    ("swell2", "Second swell", "A second swell from another direction (a crossing sea): height, period, from.",
     "More", "0–4 m, 6–20 s, 0–360°", "VM WEB PHY", "-"),
    ("swell_spread", "Swell crest length", "How long and parallel the swell's crests are.", "More", "s = 15–75",
     "VM WEB PHY", "-"),
    ("chop", "Sharp crests", "Pushes the crests together so they are sharp and the troughs wide, as real waves are. "
     "100 % = as sharp as possible without the water folding over itself.", "More", "0–100 % (never folds)",
     "VM WEB PHY", "yes"),
    ("current", "Current", "Water flowing (tide, river): speed and where to. Waves running against it get shorter and "
     "steeper, with it longer; foam and floating things drift with it.", "More", "0–3 m/s, 0–360°",
     "VW CB WEB PHY", "yes"),
    ("depth", "Waves feel the bottom", "(the existing water depth, 0081) Below about half a wavelength the waves get "
     "shorter, slower and lower (TMA). On by itself when the water is shallow for the waves.", "More",
     "1–500 m (today's Water depth)", "VM CB WEB PHY", "yes"),
    ("ripples", "Ripples", "The small ripples near the camera (a look: they do not move a vessel).", "More",
     "0–200 %", "WEB", "-"),
    ("foam_amount", "Foam amount", "More or fewer white caps than the wind gives (100 % = the measured share for the "
     "wind, Monahan 1980).", "More", "0–300 %", "WEB", "-"),
    ("foam_fade", "Foam fade", "How many seconds foam stays after a crest breaks.", "More", "1–10 s", "WEB", "yes"),
    ("height_scale", "Height for the picture", "A look only: every wave x this (for a drama shot). The numbers shown "
     "(Hs, sea state) stay the real ones and say 'shown x 1.5'.", "More", "0.5–2 x", "VM WEB PHY", "-"),
    ("quality", "Sea quality", "Low / Medium / High: how fine the waves near the camera are and how long the detail's "
     "loop is. Medium fits a usual PC.", "More", "Low · Medium · High", "WEB", "yes"),
]


def main():
    rows = [dict(key=k, label=l, tooltip=t, where=w, range=r, follow=f.split(), rebake=b) for k, l, t, w, r, f, b in C]
    common.save("controls", dict(controls=rows, follow_codes=dict(VM="vessel motion 0085", VW="Vessel at work 0154",
                                                                CB="cables into the sea 0374 / seabed 0081",
                                                                WEB="the 3D page", PHY="0312's floaters and vessels")))


if __name__ == "__main__":
    main()
