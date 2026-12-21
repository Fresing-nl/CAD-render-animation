"""PROTOTYPE of study 0789 (never merged as it is): "Render on: the server".

    parts.py        no Blender: a file as parts named by their content, the manifest, names a server accepts
    receiver.py     no Blender: the server program – takes runs, starts one Blender per graphics card, gives frames back
    sender.py       no Blender: runs on the work PC in place of queue_runner.py – same queue folder, same status.json
    card.py         in Blender on the server: one card's worker; two cards share one film frame by frame
"""
