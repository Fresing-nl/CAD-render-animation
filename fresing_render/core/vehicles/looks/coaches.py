"""What passenger trains brought (task 0905d1): the doors' colour (the choice "edges" of a paint changes it), light walls and dark floors inside, cloth of the seats, what people wear."""

LOOKS = {
    "rail_door": ((.055, .058, .064), .24, 0, .5, .8), "rail_wall": ((.56, .56, .54), .55, 0, 0, 0), "rail_floor": ((.050, .054, .062), .60, 0, 0, .3), "rail_seat": ((.020, .050, .140), .85, 0, 0, 0),
    "rail_first": ((.150, .022, .030), .85, 0, 0, 0), "rail_shell": ((.20, .205, .21), .45, 0, .2, 0), "rail_wood": ((.33, .19, .09), .45, 0, .3, 0), "rail_linen": ((.70, .70, .68), .85, 0, 0, 0),
    "skin": ((.42, .24, .16), .55, 0, 0, 0), "wear_dark": ((.020, .022, .030), .9, 0, 0, 0), "wear_red": ((.24, .030, .028), .9, 0, 0, 0), "wear_light": ((.40, .39, .36), .9, 0, 0, 0), "wear_blue": ((.050, .100, .210), .9, 0, 0, 0),
    "rail_frost": ((.15, .165, .17), .28, 0, .6, .2), "bellows": ((.026, .027, .029), .70, 0, .1, .8),
}
OWN = {"rail_door": "ce"}
