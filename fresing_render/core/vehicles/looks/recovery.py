"""Looks that recovery trucks and road works brought (task 0894f)."""
LOOKS = {
    "car_red": ((.33, .012, .010), .30, 0, 1.0, 0), "car_blue": ((.020, .070, .19), .30, 0, 1.0, 0), "car_silver": ((.42, .43, .44), .32, .55, 1.0, 0), "car_white": ((.72, .73, .73), .30, 0, 1.0, 0),
    "car_dark": ((.022, .024, .028), .30, 0, 1.0, 0),                                      # a towed car's paint
    "webbing": ((.30, .21, .02), .85, 0, 0, .3),                                              # yellow straps that have been on the road
    "lens_off": ((.075, .028, .008), .18, 0, .6, .2),                                         # an amber lamp that is off
    "tar": ((.012, .011, .011), .34, 0, .3, 0), "tar_dry": ((.030, .028, .027), .88, 0, 0, 0),      # bitumen: fresh and shining, old and dusty
    "mark_white": ((.70, .70, .67), .75, 0, 0, .2), "mark_yellow": ((.62, .40, .02), .75, 0, 0, .2),  # road marking paint, on the road and splashed on the machine
}
GRAIN = {"tar_dry": (38.0, .7, .006, 4.0)}
