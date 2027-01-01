"""Where a list row stands in the project, as Blender writes it (``fresing.animations[0]``) – without the search.

Blender's own ``path_from_id()`` looks for the row through every list of the scene, the ~11,000 rows of 2 Structure
included: 80 ms on an 11,000-part model and 0.45 s on a 25,000-part ship, at every redraw of a list that asked it
(task 0875a: 6 Animation, the axles of a vehicle, the sets of a machine on tracks). ``path_of`` looks only where such a
row can be. A kind of row that is not in ``HELD`` still gets Blender's own answer.

A new list whose rows or owner need their address: ask ``path_of``, and add its kind to ``HELD``."""
from __future__ import annotations

# the kind of row or settings -> where it is held in the scene ("[]": one of a list's rows)
HELD = {
    "FRSceneSettings": "fresing",
    "FRWeldSettings": "fresing_welds",
    "FRLifting": "fresing.lifting",
    "FRVessel": "fresing.vessel",
    "FRFloating": "fresing.floating",
    "FRVesselWork": "fresing.vessel_work",
    "FRMilling": "fresing.milling",
    "FRCnc": "fresing.cnc",
    "FRCoolant": "fresing.coolant",
    "FRSoilSettings": "fresing.soil",
    "FRCarried": "fresing.carried",
    "FRAnimation": "fresing.animations[]",
    "FRLeadMotion": "fresing.lead_motions[]",
    "FRLeadRow": "fresing.lead_motions[].rows[]",
    "FRLeadStop": "fresing.lead_motions[].stops[]",
    "FRCable": "fresing.cables[]",
    "FRSpool": "fresing.spools[]",
    "FRTrack": "fresing.tracks[]",
    "FRTrackRide": "fresing.track_rides[]",
    "FRTrackSet": "fresing.track_rides[].sets[]",
    "FRTransporter": "fresing.transporters[]",
    "FRTransporterLoad": "fresing.transporters[].loads[]",
    "FRVehicleAxle": "fresing.vehicle_rigs[].axles[]",
    "FRWayCover": "fresing.waycovers[]",
    "FRLiftLoad": "fresing.lifting.loads[]",
}
STATS = {"found": 0, "searched": 0}         # tests, the PC check: how often Blender's own search was needed


def _walk(holder, names: list, path: str, item):
    """The address of ``item`` below ``holder``, or None."""
    name, rest = names[0], names[1:]
    listed = name.endswith("[]")
    name = name.removesuffix("[]")
    value = getattr(holder, name, None)
    if value is None:
        return None
    path = f"{path}.{name}" if path else name
    for at, it in (((f"{path}[{i}]", x) for i, x in enumerate(value)) if listed else ((path, value),)):
        got = _walk(it, rest, at, item) if rest else (at if it == item else None)
        if got:
            return got
    return None


def path_of(item) -> str:
    """The same text as ``item.path_from_id()`` ('' = the ID itself). Raises what that raises for a row that is gone."""
    held = HELD.get(item.bl_rna.identifier)
    if held:
        got = _walk(item.id_data, held.split("."), "", item)
        if got:
            STATS["found"] += 1
            return got
    STATS["searched"] += 1
    return item.path_from_id()
