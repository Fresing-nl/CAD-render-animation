"""The names of turnouts and crossings for somebody who is no railwayman (task 0904d; for 0904c's list). No Blender.

``KINDS``: every kind once – its plain name, one sentence that says what it is for, the rows of ``rail_types.POINTS`` it has (the first is the usual
one) and the picture beside it (``tasks/0904_page/d/img/<id>.jpg``). ``THINGS``: what may stand at one, by the names of ``rail_inlay.Chosen``."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Kind:
    id: str
    name: str
    words: str                  # what it is for
    rows: tuple = ()
    moves: str = ""             # what goes over: "" = nothing


KINDS = {k.id: k for k in (
    Kind("turnout", "Turnout", "One track splits into two: a train goes straight on or off to the side.",
         ("1:9", "NL 1:9", "NL 1:7", "NL 1:12", "NL 1:15", "NL 1:18.5", "1:4.5", "1:7", "1:9 300", "1:12", "1:14", "1:18.5", "UK 1:7", "UK 1:8",
          "UK 1:9.25", "UK 1:10.75", "US 8", "US 10", "US 20"), "its two blades"),
    Kind("fast", "Fast turnout", "For lines where trains branch off at 100 km/h and more: very long, and the point where the rails cross moves too, so no wheel "
         "meets a gap.", ("NL 1:34.7", "1:26.5", "haul 1:20"), "its blades and the point"),
    Kind("wye", "Wye turnout", "One track splits into two that both bend away, one to each side: short of room, or no main direction.",
         ("wye 1:9", "wye 1:15"), "its two blades"),
    Kind("three_way", "Three-way turnout", "One track splits into three in one place: for yards where there is no room for two turnouts in a row.",
         ("three-way",), "two pairs of blades"),
    Kind("crossover", "Crossover", "Two turnouts between two tracks side by side: a train changes over to the other track.", (), "the blades of both turnouts"),
    Kind("scissors", "Scissors crossover", "Two crossovers through each other: a train changes over either way in one short place, as in front of a station.",
         (), "the blades of all four turnouts"),
    Kind("crossing", "Crossing", "Two tracks cross and a train can only go straight over: nothing moves.", ("diamond 1:9", "diamond 1:4.5", "diamond")),
    Kind("single_slip", "Single slip", "A crossing where a train can also change to the other track, on one side.", ("single slip 1:9",), "blades at both ends"),
    Kind("double_slip", "Double slip", "A crossing where a train can change to the other track on both sides: every way in to every way out, in the room of one crossing.",
         ("double slip 1:9",), "blades at both ends"),
    Kind("tram", "Tram turnout", "A turnout in the street: grooved rails that lie level with the paving, tight bends.", ("tram 25", "tram 50", "tram 100"), "its two blades"),
    Kind("gauntlet", "Tracks slid into each other", "Two tracks share one narrow place, a bridge or a street, without any blades: one train at a time (a gauntlet track).",
         ("gauntlet",)),
    Kind("turntable", "Turntable", "A bridge that turns: it brings a locomotive to one of many tracks round it, or turns it about.", ("turntable",), "the bridge turns"),
    Kind("traverser", "Traverser", "A bridge that slides sideways: it brings a wagon from one track of a workshop to the next.", ("traverser",), "the bridge slides"),
    Kind("derailer", "Derailer", "A shoe on the rail that throws a runaway wagon off before it reaches the main track.", ("derailer",), "the shoe folds away"),
    Kind("expansion", "Expansion joint", "At a long bridge the rails grow and shrink with the weather: here one end slides along the other.", ("expansion",)),
    Kind("buffer", "Buffer stop", "The end of a track: it stops a train that rolls too far.", ("buffer",)),
)}

THINGS = {
    "machine": ("Point machine", "The grey box beside the blades: its motor pushes them over."),
    "hand": ("Hand lever", "Moved by hand: the weight on the lever holds the blades down on their side."),
    "lantern": ("Lantern", "Turns with the blades and shows which way they lie."),
    "heater": ("Heating", "Strips on the rails and a cabinet beside the track: no snow and ice between the blades."),
    "rails": ("Buffer stop of bent rails", "The common one in yards."),
    "timber": ("Buffer stop of timber", "Old sidings and harbours."),
    "frame": ("Buffer stop that slides", "Clamped on the rails, it brakes a train softly: stations."),
    "block": ("Concrete block", "Factories and trams."),
    "sand": ("Heap of sand", "Old sidings and quays."),
    "shoes": ("Wheel stops", "Two small shoes on the rails: sheds and workshops."),
}


def kind_of(row: str) -> Kind | None:
    """The kind a row of ``rail_types.POINTS`` belongs to."""
    return next((k for k in KINDS.values() if row in k.rows), None)
