"""What stands between a transporter's bed and its load, and our own loads (task 0889d)."""

LOOKS = {
    "support_blue": ((.018, .085, .30), .46, 0, .12, .8), "support_yellow": ((.66, .39, .015), .46, 0, .12, .8), "support_grey": ((.20, .215, .23), .5, 0, .1, .8),
    "support_red": ((.36, .035, .02), .46, 0, .12, .8),
    "timber": ((.40, .265, .135), .82, 0, 0, .3), "timber_dark": ((.27, .175, .09), .86, 0, 0, .3), "timber_pale": ((.50, .36, .20), .8, 0, 0, .3),
    "timber_new": ((.62, .45, .26), .78, 0, 0, .3), "timber_new_pale": ((.68, .51, .31), .76, 0, 0, .3), "bongossi": ((.125, .058, .034), .74, 0, 0, .3), "bongossi_dark": ((.085, .041, .026), .78, 0, 0, .3),
    # as the app's own materials say it (core/materials_lib: galvanized, concrete, felt, wood, here in linear light; steel without paint darker than a machined one)
    "support_galv": ((.60, .61, .62), .38, 1, 0, .4), "support_bare": ((.30, .275, .255), .52, .75, 0, .5), "support_concrete": ((.34, .33, .305), .86, 0, 0, .4), "pad_felt": ((.16, .16, .17), 1.0, 0, 0, .2),
    "pad_ply": ((.46, .31, .17), .7, 0, 0, .2), "pad_ply_dark": ((.27, .165, .085), .75, 0, 0, .2),
    "pad_rubber": ((.018, .018, .019), .78, 0, 0, .2), "tensioner_red": ((.42, .03, .02), .42, 0, .15, .3), "support_tread": ((.36, .37, .38), .5, .65, 0, .5),
    "load_red": ((.27, .045, .03), .52, 0, .05, .6), "load_grey": ((.33, .36, .38), .48, 0, .08, .6), "load_yellow": ((.68, .43, .02), .42, 0, .15, .5), "load_white": ((.70, .71, .70), .38, 0, .2, .5),
    "load_steel": ((.21, .185, .165), .58, .45, 0, .4), "load_green": ((.10, .19, .16), .45, 0, .12, .5), "load_inside": ((.24, .20, .15), .65, 0, 0, .3), "load_copper": ((.45, .25, .12), .35, .7, 0, .2),
    "load_wrap": ((.52, .54, .55), .33, 0, .2, .3)}
GRAIN = {"timber_new": (30.0, .3, .003, 5.0), "timber_new_pale": (30.0, .3, .003, 5.0), "bongossi": (34.0, .4, .005, 5.0), "bongossi_dark": (34.0, .4, .005, 5.0), "support_galv": (70.0, .28, .001, 3.0),
         "support_bare": (9.0, .35, .002, 5.0), "support_concrete": (3.0, .16, .003, 6.0), "pad_felt": (220.0, .3, .004, 2.0),
         "timber": (30.0, .35, .004, 5.0), "timber_dark": (30.0, .4, .004, 5.0), "timber_pale": (30.0, .35, .004, 5.0), "load_steel": (6.0, .2, .003, 4.0), "support_tread": (120.0, .5, .002, 1.0)}
