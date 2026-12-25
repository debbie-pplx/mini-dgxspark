"""Spark 7.6 front lamp cassette: two coaxial seats, no glue or loose cover.

Print emitter-side flat on the bed. Seat the two boards emitters forward
with the lower notch at the centre floor light. Hold both backs while
lowering the cassette behind the grille. The four shell ribs retain the
boards outside the solder pads; the lid limits upward travel of the carrier.
"""
from model import rounded_box, m3d
from electronics76 import JEWEL_Y

Z = 15.6
CENTRES = (-12.05, 12.05)
SHOULDER = 1.50
POCKET_R = 11.70
LIP_R = 11.30


def _disk(r, h):
    return m3d.Manifold.cylinder(h, r, quality=128)


def frame():
    part = rounded_box(48.8,25,6,.8)
    for x in CENTRES:
        # Retain a 0.70 mm web between seats. The shoulder references the
        # PCB face, not LED packages. 4.50 mm of rear depth to the rim.
        part -= _disk(POCKET_R,6).translate([x,0,SHOULDER])
        part -= _disk(LIP_R,8).translate([x,0,-1])
    # In print coordinates +Y maps to the floor on assembly.
    return part-rounded_box(6.4,5,9,.55).translate([0,11.3,-1])


def print_parts():
    return [('Twin Jewel','charcoal',frame())]


def installed_parts():
    return [(n,c,p.rotate([-90,0,0]).translate([0,JEWEL_Y,Z]))
            for n,c,p in print_parts()]


def mocks():
    """Nominal v7.5 module, pads and LED packages, at the revised datum."""
    items = []
    for x in CENTRES:
        items.append(_disk(11.501,4.5).rotate([-90,0,0]).translate(
            [x,JEWEL_Y+SHOULDER,Z]))
        for dx,dz in [(-2,-4),(-2.3,4),(2,-4),(2,4)]:
            items.append(rounded_box(3,3,3,.3).rotate([-90,0,0]).translate(
                [x+dx,JEWEL_Y+6,Z+dz]))
        for dx,dz,a in [(0,0,0),(0,8,0),(6.9,4,60),(6.9,-4,120),
                        (0,-8.2,180),(-6.9,-4,240),(-6.9,4,300)]:
            items.append(rounded_box(5,5,.7,.01).rotate([0,0,a]).rotate(
                [-90,0,0]).translate([x+dx,JEWEL_Y+SHOULDER-.7,Z+dz]))
    return items
