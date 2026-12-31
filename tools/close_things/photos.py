"""1034a - the photos each thing is held against: the file on Wikimedia Commons, who made it, its licence, and the places read off it (pixels
of the 960 or 1920 wide picture). The photos themselves are fetched, not kept here."""

PHOTOS = {
    "chair": [
        ("Klappstuhl-Holz", 960, 1280, [
            ("hinge, right", (229, 94, 648), (791, 382)), ("seat hinge, right", (229, -8, 421), (704, 669)), ("hinge, left", (-190, 94, 648), (379, 339)),
            ("front foot, left", (-221, -214, 0), (143, 1122)), ("front foot, right", (221, -214, 0), (557, 1224)), ("rear foot, right", (199, 194, 0), (793, 1090)),
            ("rear foot, left", (-199, 194, 0), (438, 1012)), ("top, right", (221, 183, 858), (839, 120)), ("top, left", (-221, 183, 858), (403, 92)),
            ("seat, front left", (-188, -286, 419), (109, 681)), ("seat, front right", (188, -286, 419), (461, 743)), ("front stretcher, left", (-214, -135, 168), (191, 915)),
            ("front stretcher, right", (214, -135, 168), (597, 999)), ("top slat, right", (214, 172, 845), (811, 140)), ("top slat, left", (-214, 172, 845), (391, 113)),
            ("lower slat, right", (214, 114, 709), (776, 299)), ("lower slat, left", (-214, 114, 709), (374, 258))]),
        ("Folding-ikea-chairs", 960, 1280, [
            ("top, left", (-221, 183, 858), (762, 430)), ("front foot, left", (-221, -214, 0), (549, 975)), ("front foot, right", (221, -214, 0), (724, 1121)),
            ("seat, front left", (-188, -286, 430), (525, 694)), ("seat, front right", (188, -286, 430), (678, 759)), ("seat hinge, right", (229, -8, 421), (870, 761)),
            ("front stretcher, left", (-214, -125, 192), (573, 888)), ("front stretcher, right", (214, -125, 192), (741, 1012)),
            ("hinge, right", (229, 94, 648), (947, 586)), ("hinge, left", (-190, 94, 648), (724, 555)), ("top slat, left", (-214, 172, 845), (758, 450))]),
        ("Despliegue-de-sillas-plegables-de-madera", 960, 720, [
            ("top, right", (221, 197, 855), (121, 378)), ("top, left", (-221, 197, 855), (303, 417)), ("hinge, left", (-229, 94, 648), (344, 545)),
            ("hinge, right", (190, 94, 648), (174, 500)), ("seat, front left", (-188, -286, 450), (533, 647)), ("seat hinge, left", (-229, -8, 421), (421, 689)),
            ("back rail, left", (-172, 130, 425), (298, 662)), ("back rail, right", (172, 130, 425), (156, 627))]),
    ],
    "barbecue": [
        ("Weber-bbq-in-HDR-3757801996-", 960, 1454, [
            ("foot", (0, -290, 0), (168, 1408)), ("wheel, right", (296, 128, 76), (602, 1256)), ("wheel, left", (-277, 128, 76), (218, 1175)),
            ("rim, left", ("ring", 295, 767, -1), (103, 644)), ("rim, right", ("ring", 295, 767, 1), (576, 657)), ("lid handle", (0, 0, 990), (344, 480)),
            ("side handle", (0, -324, 738), (188, 694)), ("ash pan, left", ("ring", 175, 330, -1), (202, 1025)), ("ash pan, right", ("ring", 175, 330, 1), (478, 1018))]),
        ("We-have-ignition-144569868-", 960, 1440, [
            ("foot", (0, -290, 0), (183, 1303)), ("near wheel", (296, 128, 76), (497, 1369)), ("far wheel", (-277, 128, 76), (621, 1218)),
            ("rim, left", ("ring", 285, 771, -1), (196, 723)), ("rim, right", ("ring", 285, 771, 1), (695, 728)), ("side handle, left", (0, -324, 738), (188, 728)),
            ("side handle, right", (0, 324, 738), (717, 762)), ("ash pan, left", ("ring", 175, 330, -1), (291, 1096)), ("ash pan, right", ("ring", 175, 330, 1), (590, 1086))]),
        ("Charcoal-Kettle-Grills", 960, 1280, [
            ("rim, left", ("ring", 295, 767, -1), (437, 434)), ("rim, right", ("ring", 295, 767, 1), (922, 433)), ("side handle", (0, -324, 738), (699, 552)),
            ("lid handle", (0, 0, 990), (677, 239)), ("wheel, right", (277, 128, 76), (836, 785)), ("leg socket", (0, -152, 486), (680, 695))]),
    ],
    "bike": [
        ("Dutch-bicycle", 960, 620, [
            ("front axle", (561, -70, 358), (745, 421)), ("front tyre, right", (919, 0, 358), (909, 421)), ("front tyre, top", (561, 0, 715), (756, 258)), ("front tyre, bottom", (561, 0, 0), (744, 584)),
            ("rear tyre, left", (-918, 0, 388), (64, 396)), ("rear tyre, bottom", (-560, 0, 30), (227, 562)), ("crank axle", (-90, -87, 316), (444, 432)), ("chain case, front", (21, -62, 318), (497, 432)),
            ("saddle, back", (-436, 0, 935), (296, 147)), ("saddle, nose", (-179, 0, 912), (405, 167)), ("near grip, end", (-22, -288, 1012), (490, 126)), ("far grip, end", (-22, 288, 1012), (495, 106)),
            ("lamp", (420, 0, 910), (685, 163)), ("handlebar, front", (262, 0, 1022), (610, 114)), ("head tube, top", (272, 0, 860), (622, 204)), ("stand foot", (-520, -128, 0), (245, 588)),
            ("seat lug", (-300, 0, 805), (352, 208)), ("rack, end", (-791, 0, 835), (125, 190))]),
        ("Roadster-bicycle-Dutch-", 960, 636, [
            ("front axle", (561, -70, 358), (723, 419)), ("front tyre, right", (919, 0, 358), (881, 415)), ("front tyre, top", (561, 0, 715), (734, 255)), ("front tyre, bottom", (561, 0, 0), (725, 570)),
            ("rear tyre, left", (-918, 0, 388), (67, 401)), ("rear tyre, bottom", (-560, 0, 30), (225, 548)), ("crank axle", (-90, -87, 316), (433, 425)), ("chain case, front", (21, -62, 318), (482, 426)),
            ("saddle, back", (-436, 0, 935), (274, 159)), ("saddle, nose", (-179, 0, 912), (392, 151)), ("near grip, end", (-22, -288, 1012), (478, 123)), ("far grip, end", (-22, 288, 1012), (484, 108)),
            ("lamp", (420, 0, 910), (674, 168)), ("handlebar, front", (262, 0, 1022), (597, 119)), ("head tube, top", (272, 0, 860), (604, 189)), ("stand foot", (-520, -128, 0), (253, 580)),
            ("seat lug", (-300, 0, 805), (340, 202)), ("rack, end", (-791, 0, 835), (118, 197))]),
        ("Raleigh-The-all-Steel-Bicycle", 960, 640, [
            ("front axle", (561, -70, 358), (744, 422)), ("front tyre, right", (919, 0, 358), (919, 409)), ("front tyre, bottom", (561, 0, 0), (748, 564)), ("front tyre, top", (561, 0, 715), (739, 263)),
            ("rear tyre, left", (-918, 0, 388), (32, 431)), ("rear tyre, bottom", (-560, 0, 30), (211, 588)), ("crank axle", (-90, -87, 316), (434, 475)), ("chain case, front", (21, -62, 318), (495, 468)),
            ("saddle, back", (-436, 0, 935), (241, 131)), ("saddle, nose", (-179, 0, 912), (394, 144)), ("near grip, end", (-22, -288, 1012), (527, 144)), ("lamp", (420, 0, 910), (704, 104)),
            ("head tube, top", (272, 0, 860), (608, 174)), ("seat lug", (-300, 0, 805), (316, 196))]),
    ],
    "bag": [
        ("Duffel-bag-on-the-floor-next-to-a-chair-9XiN0r2NWSM-", 960, 640, [
            ("near end, top", (250, 0, 258), (505, 292)), ("near end, foot", (280, -85, 3), (418, 574)), ("near end, back", (265, 125, 130), (553, 440)),
            ("near end, front", (262, -123, 150), (402, 350)), ("far end, top", (-250, 0, 258), (215, 238)), ("far end, front", (-265, -123, 130), (80, 347)),
            ("far end, foot", (-280, -96, 5), (84, 469)), ("near ring", (108, -78, 203), (326, 348)), ("far ring", (-108, -78, 203), (235, 311)),
            ("near band, foot", (108, -107, 5), (293, 541)), ("far band, foot", (-108, -107, 5), (161, 498))]),
        ("Florsheim-Shoes-Philippines-duffel-creamD", 960, 587, [
            ("far end, top", (-250, 0, 258), (98, 129)), ("near end, top", (250, 0, 258), (866, 85)), ("near end, foot", (279, -90, 4), (897, 513)),
            ("far end, foot", (-279, -90, 4), (72, 431)), ("near ring", (108, -78, 203), (616, 190)), ("far ring", (-108, -78, 203), (303, 199)),
            ("near band, foot", (108, -107, 5), (622, 500))]),
        ("Florsheim-Shoes-Philippines-duffel-bag1", 960, 584, [
            ("left end, top", (-250, 0, 258), (119, 152)), ("right end, top", (250, 0, 258), (857, 147)), ("left end, foot", (-279, -90, 4), (6, 492)),
            ("right end, foot", (279, -90, 4), (953, 492)), ("left band, foot", (-108, -107, 5), (335, 490)), ("right band, foot", (108, -107, 5), (605, 490))]),
    ],
    "radio": [
        ("Citizens-Band-CB-Cobra-18-WX-ST-II-without-microphone", 960, 561, [
            ("back, left, top", (-78, 89, 65), (64, 85)), ("front, left, top", (-78, -89, 65), (241, 332)), ("front, left, foot", (-78, -89, 14), (260, 536)),
            ("front, right, top", (78, -89, 65), (932, 204)), ("front, right, foot", (78, -89, 14), (894, 358)), ("back, right, top", (78, 89, 65), (572, 46)),
            ("back, left, foot", (-78, 89, 14), (81, 243))]),
        ("10-Meter-2Way-Radio", 858, 530, [
            ("front, left, top", (-78, -89, 65), (320, 218)), ("front, left, foot", (-78, -89, 14), (331, 347)), ("front, right, top", (78, -89, 65), (801, 242)),
            ("front, right, foot", (78, -89, 14), (783, 413)), ("back, right, top", (78, 89, 65), (811, 121)), ("back, left, top", (-78, 89, 65), (474, 103))]),
        ("1970s-Zodiac-M-5026-27-MHz-AM-marine-communication-radio-Hok", 960, 665, [
            ("front, left, top", (-78, -89, 65), (262, 330)), ("front, left, foot", (-78, -89, 14), (262, 508)), ("front, right, top", (78, -89, 65), (790, 231)),
            ("front, right, foot", (78, -89, 14), (800, 505))]),
    ],
    "gloves": [                 # one glove of the pair, palm up, in its own place: x across from the middle finger's seam, y from the hem
        ("New-gloves-Sunday-October-28-2018-30665134027", 960, 717, [
            ("fore finger", (-51, 231, 8), (187, 120)), ("middle finger", (-21, 247.5, 8), (277, 89)), ("ring finger", (17, 241, 8), (371, 104)),
            ("little finger", (50, 218, 8), (453, 157)), ("thumb", (5, 176, 26), (334, 250)), ("wrist, left", (-38, 55, 8), (229, 502)),
            ("wrist, right", (38.5, 55, 8), (404, 481)), ("hem, left", (-62, 14, 6), (150, 599)),
            ("right glove, little finger", (98, 218, 8), (538, 176)), ("right glove, ring finger", (131, 241, 8), (614, 108)),
            ("right glove, middle finger", (168, 247.5, 8), (690, 90)), ("right glove, fore finger", (199, 231, 8), (776, 126)), ("right glove, hem", (210, 14, 6), (850, 632))]),
        ("Cowhide-leather-gloves-P1000228", 960, 721, [
            ("fore finger", (-51, 231, 8), (254, 103)), ("middle finger", (-21, 247.5, 8), (339, 76)), ("ring finger", (17, 241, 8), (411, 93)),
            ("little finger", (50, 218, 8), (477, 142)), ("thumb", (5, 176, 26), (394, 275)), ("wrist, left", (-38, 55, 8), (267, 502)),
            ("hem, left", (-62, 14, 6), (226, 594)), ("crotch, first", (-34.5, 160, 10), (311, 275)), ("crotch, last", (33.5, 156, 10), (432, 257))]),
        ("Leather-gloves-palms-P1010047", 960, 721, [
            ("fore finger", (-51, 231, 8), (175, 141)), ("middle finger", (-21, 247.5, 8), (254, 100)), ("ring finger", (17, 241, 8), (333, 110)),
            ("little finger", (50, 218, 8), (411, 157)), ("crotch, first", (-34.5, 160, 10), (228, 312)), ("crotch, middle", (-.5, 164, 10), (298, 320)),
            ("crotch, last", (33.5, 156, 10), (368, 307)), ("hem, left", (-62, 14, 6), (160, 648)), ("hem, right", (62, 14, 6), (394, 644))]),
    ],
}

KNOWN = {"gloves": dict(lens=2.), "bag": dict(level=True)}     # flat gloves say nothing about the lens, a soft bag nothing about a camera held askew
