"""Render on the server (task 0878a, study 0789). No file here is imported by the app: each runs as its own program.

    sender.py     on the user's PC, in place of queue_runner.py: the same queue folder in, the same status.json out
    client.py     the PC's one connection to the server (the only file here that reaches the network from the PC)
    receiver.py   the server program: who may ask, what is asked
    farm.py       on the server: the runs, one Blender per graphics card, which one hangs or died, what is deleted when
    store.py      on the server: a user's files, once on the disk, found again by the parts they are made of
    card.py       in Blender on the server: one graphics card's worker
    share.py      how several Blenders share one film: a frame is taken by making its claim file
    parts.py      what both sides agree on: a file as parts, names, addresses, the list of a run (the manifest)

Only the standard library; hand-over note: tasks/0878/SERVER-API.md."""
