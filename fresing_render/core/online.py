"""Task 0520 (owner's pick P8): "Allow online access" where Updates and Assets say it is off – what the row says.

Blender has ONE switch for every add-on: Preferences > System > Network > Allow Online Access. The installer switches
it on for the app's update check; a user who switched it off (or a Blender started with ``--offline-mode``) had only a
line saying where the switch is (0496). Now the app offers a button that switches it on and saves Blender's
preferences – unless the organisation's set-up file (``.frsetup``, ``{"assets": {"online": false}}``, task 0507)
keeps the app off line: then there is no button, and the row says who decides. Plain Python, no Blender.
"""

from __future__ import annotations

BUTTON = "Allow online access"
MEANS = ("The app may then check for updates and fetch libraries. This switches on Blender's own setting "
         "(Preferences > System > Network) and keeps it.")
OFF = "Online access is off: the app does not check for updates or fetch anything."
STARTED_OFFLINE = ("Blender was started off line (--offline-mode): the app goes on line only when it is started "
                   "normally again.")
DONE = "Online access is on: the app checks for updates and may fetch libraries."
SAVE_FAILED = "Online access is on for now, but it could not be kept for the next start: {why}"


def company_line(names: list[str]) -> str:
    """Who decides, when a set-up file keeps the app off line."""
    who = ", ".join(n for n in names if n) or "your organisation"
    return (f"Online access is off and stays off: your organisation's set-up ({who}) decides this. Ask whoever "
            "gave you that set-up.")


def row(on: bool, started_offline: bool = False, company: list[str] | None = None) -> dict:
    """What the row shows: {"show": anything at all, "button": the button is there, "lines": [text, …]}.
    Nothing when online access is on."""
    if on:
        return {"show": False, "button": False, "lines": []}
    if company:
        return {"show": True, "button": False, "lines": [company_line(company)]}
    if started_offline:
        return {"show": True, "button": False, "lines": [OFF, STARTED_OFFLINE]}
    return {"show": True, "button": True, "lines": [OFF, MEANS]}


def deciders(setups: list) -> list[str]:
    """The set-ups (company or department level) that switch the online sources off – the strictest wins, as in
    ``locations.assets_policy``. ``setups`` = [(Setup, …)]; each gives its badge and name."""
    out = []
    for lvl in ("company", "department"):
        for item in setups:
            s = item[0]
            if s.level == lvl and (s.assets or {}).get("online") is False:
                name = f"{s.name} [{s.badge}]" if s.badge and s.badge != s.name else s.name
                if name not in out:
                    out.append(name)
    return out
