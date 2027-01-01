"""Owner examples. Each row orders one assembly through the vehicle page fields."""
from fresing_render.core.vehicles import spec

# Cab, size, hand, rim, column, dash, instruments, driver, base, arm, lever, console, floor, lining, cover.
EXAMPLES = (
    "long_round high left slotted boot modular rings head swivel long stick none crown padded grained",
    "electric day right wing lift split glass high air short stalk tray level pull twill",
    "site day left padded tube radio hybrid low air short short cups stock shelf grained",
    "long_round sleeper right dish tube straight pods sport open short stalk cups level padded suede",
    "long_square high left wing lift wrap glass high air short stalk none stock pressed microfibre",
    "electric day left flat lift bridge hybrid head air pod stalk bin stock pull smooth",
    "long_round extra_high right thin tube straight rings low box none rotary none stock pressed herringbone",
    "electric high left padded tube modular pods sport air long stalk cups spine padded check",
    "long_round high left flat lift split glass head air short short cups stock shelf pinstripe",
    "electric day right slotted tube radio hybrid low open none stick cups stock pull velour",
)


def truck(index):
    kind, size, drive, rim, column, dash, gauges, driver, base, arm, lever, console, floor, lining, cover = EXAMPLES[index].split()
    sp = spec.new("truck", design="truck_"+kind, quality="full", seed=3)
    choices = dict(cab=size, drive="standard" if drive == "left" else "right",
                   in_wheel=rim+"_wheel", in_wheel_column=column,
                   in_dashboard=dash+"_dash", in_instruments=gauges+"_gauges",
                   in_driver_seat=driver+"_seat", in_driver_seat_base=base, in_driver_seat_arm=arm,
                   in_driver_seat_material="cab_"+cover, in_driver_seat_sewing="diamonds" if index%3 == 0 else "double",
                   in_levers=lever+"_shift", in_levers_console=console,
                   in_linings=lining+"_card", cab_load="few")
    if floor != "stock":
        choices["in_tunnel"] = floor+"_deck"
    sp = spec.change(sp, **choices)
    assert all(sp[k] == v for k, v in choices.items())
    return sp
