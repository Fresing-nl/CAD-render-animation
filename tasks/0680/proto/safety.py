"""Task 0680 prototype: the simulator's write guard – it writes ONLY to a simulated PLC (report §3).

Four locks, all of which must open before the first write; anything else = the simulator only READS (as Fresing Render
always does, study 0589 pick 5):

1. **The address.** Writing is allowed only to an endpoint on the user's own allow-list. Out of the box the list is
   loopback only (127.0.0.1 / localhost / ::1) – where PLCSIM Advanced's OPC UA server is reached in its local set-up.
   An address of PLCSIM's virtual Ethernet adapter must be added by hand, by its exact address, never a range.
2. **The server says what it is.** The OPC UA server's application URI must be on the list the user approved for
   that address (a real machine's PLC has another one).
3. **The program says it is simulated.** The PLC program must hold "DB_Sim"."Simulation" = TRUE (the company's own
   program sets it only on a simulated CPU – report §3: e.g. when it finds none of its real I/O stations). The
   simulator checks it at connect and every second; FALSE or missing → writing stops at once.
4. **Nothing writes by default.** Writing is off until the user ticks "This is a simulated PLC" for that endpoint;
   the panel then shows a red "WRITING TO A SIMULATED PLC" bar for as long as it writes.

``check`` returns (allowed, the plain words to show). It never connects anywhere itself.
"""
from __future__ import annotations

from urllib.parse import urlparse

LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def check(url: str, allow: dict, ticked: bool, app_uri: str | None, sim_flag: bool | None) -> tuple[bool, str]:
    """``allow`` = {host: [approved application URIs]} – the user's list; ``ticked`` = the user's "simulated PLC" tick;
    ``app_uri`` / ``sim_flag`` = what the server answered (None = not read / missing)."""
    host = (urlparse(url).hostname or "").lower()
    if host not in allow:
        return False, (f"Read only: {host} is not on your list of simulated PLCs. The simulator writes only to a "
                       "simulated PLC on this PC (PLCSIM Advanced) – never to a PLC that runs a machine.")
    if not ticked:
        return False, "Read only: tick 'This is a simulated PLC' to let the panel's buttons reach it."
    if app_uri is None or app_uri not in allow[host]:
        return False, (f"Read only: the PLC at {host} calls itself '{app_uri}', which is not the simulated PLC you "
                       "approved. Check that this is PLCSIM Advanced, not a machine.")
    if sim_flag is not True:
        return False, ('Read only: the PLC program does not say it runs simulated ("DB_Sim"."Simulation" is '
                       f"{'missing' if sim_flag is None else 'FALSE'}). A machine's PLC never gets a write.")
    return True, "WRITING TO A SIMULATED PLC"


def default_allow() -> dict:
    return {h: ["urn:fresing:test:simulated-plc"] for h in LOOPBACK}


if __name__ == "__main__":
    A = default_allow()
    cases = [("opc.tcp://192.168.0.10:4840", True, "urn:fresing:test:simulated-plc", True),
             ("opc.tcp://127.0.0.1:4840", False, "urn:fresing:test:simulated-plc", True),
             ("opc.tcp://127.0.0.1:4840", True, "urn:machine:plc:line3", None),
             ("opc.tcp://127.0.0.1:4840", True, "urn:fresing:test:simulated-plc", False),
             ("opc.tcp://127.0.0.1:4840", True, "urn:fresing:test:simulated-plc", True)]
    for c in cases:
        print(check(c[0], A, c[1], c[2], c[3]))
