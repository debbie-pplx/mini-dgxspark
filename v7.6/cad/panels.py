"""Spark 7.6 slide-in fascias, in print coordinates (mm), backing on bed.

The 0.4 mm nozzle gets straight 2.00 mm AF openings on 3.00 mm centres:
1.00 mm between neighbours, >=0.90 mm around each hole at boundaries.
Omit whole cells instead of clipping them. No flared mouths, pointed cusps,
random tiny throats or mid-print changes in wall thickness.

The compact aperture accepts the *centred* boot mock, not every USB-C cable.
Print usb_gauge() and try the actual cable. For a larger moulding, print the
matched usb_gauge(True) and rear(True) (original v7.5 clearance) instead.
"""

import math

import manifold3d as md
import numpy as np


USB_W, USB_H, USB_R = 12.2, 6.6, 1.8
USB_LARGE = (13.0, 7.5, 2.2)
USB_CENTRE = (-12.0, 6.95)
PITCH, FLATS, FILLET = 3.0, 2.0, .40
STEP = PITCH * math.sqrt(3) / 2
EDGE = .90


def _rect(w, h, r, x=0, y=0):
    from model import rounded_rect_pts
    return md.CrossSection([rounded_rect_pts(w, h, r)]).translate([x, y])


def _aperture(larger_usb=False, x=USB_CENTRE[0]):
    dims = USB_LARGE if larger_usb else (USB_W, USB_H, USB_R)
    return _rect(*dims, x, USB_CENTRE[1])


def usb_gauge(larger_usb=False):
    """Actual panel thickness; place bottom 0.8 mm above the shell floor datum."""
    return (_rect(32, 28.6, .6) - _aperture(larger_usb, 0)).extrude(2.2)


def plug_mock(larger_usb=False):
    """Centred full-depth insertion sweep from the inner wall outwards."""
    from model import USBC_Z, rounded_box
    w, h, r = (12.2, 6.6, 1.8) if larger_usb else (11.4, 5.8, 1.4)
    return rounded_box(w, h, 25, r).rotate([-90, 0, 0]).translate([12, 36.1, USBC_Z])


def _hex():
    # Tangential 60 degree corner arcs; flats normal to the six neighbours.
    angles = np.radians(np.arange(30, 390, 60))[:, None]
    arc = angles + np.radians(np.linspace(-30, 30, 5))
    centres = (FLATS - 2 * FILLET) / math.sqrt(3)
    return np.stack([centres * f(angles) + FILLET * f(arc)
                     for f in (np.cos, np.sin)], axis=-1).reshape(-1, 2)


def _grille(front, larger_usb=False):
    panel = _rect(80, 28.6, .9)
    if front:
        for x in (-30.6, 30.6):
            panel -= _rect(17, 24, 3.5, x)
        rows = [((j - 4.5) * STEP, j % 2) for j in range(10)]
        limit = 19.5
    else:
        panel -= _port_strip() + _aperture(larger_usb)
        # Align the second row with the six backing slots on the 6 mm grid.
        # A slightly shorter trim leaves room for a complete bottom row.
        rows = [(-12.15, 0)] + [(12.275 - j * STEP, j % 2) for j in range(4)]
        limit = 36
    safe = panel.offset(-EDGE)
    cell = _hex()
    holes = []
    for y, stagger in rows:
        for i in range(-13, 14):
            x = PITCH * (i + stagger / 2)
            if abs(x) > limit:
                continue
            outline = cell + (x, y)
            if (md.CrossSection([outline]) - safe).is_empty():
                holes.append(outline)
    return panel - md.CrossSection(holes), holes


def build_front_grille():
    from badge import paths
    from model import rounded_box
    base = rounded_box(80, 28.6, .6, .9)
    lattice = _grille(True)[0].extrude(4).translate([0, 0, .6])
    bowl = md.Manifold.cylinder(14, 3.65, quality=48).rotate([90, 0, 0]).translate([0, 7, 0])
    for y in (-7, 7):
        bowl += md.Manifold.sphere(3.65, 40).translate([0, y, 0])
    pads = []
    for sign in (-1, 1):
        pad = rounded_box(16.4, 23.4, 3.8, 3.2).translate([30.6 * sign, 0, .6])
        pads.append(pad - bowl.translate([34.2 * sign, 0, 5.25]))

    shape, word = paths()
    ink = word.extrude(.6).translate([0, 0, 3.8])
    lens = rounded_box(4.5, 6.3, 4.2, .35).translate([-26.6, 6.95, 0])
    mark = rounded_box(4.5, 6.3, .4, .35).translate([-26.6, 6.95, 3.8])
    aperture = shape.extrude(.3).translate([0, 0, 4.2])
    veil = rounded_box(40, 16, .6, 1).translate([0, .7, 0])
    base = base - lens - veil
    grips = (pads[0] - lens - aperture - ink) + pads[1]
    return [('Diffuser', 'lime', veil), ('shadow', 'charcoal', base),
            ('foam', 'gold', lattice), ('grips', 'sand', grips),
            ('signal', 'lime', mark), ('type', 'gold', ink)]


def _port_strip():
    return _rect(74, 12.2, 2.5, 0, -3.9)


VENT_X = (-27, 3, 9, 15, 21, 27)


def rear(larger_usb=False):
    from model import pin, rounded_box, vent_paths

    def box(w, h, r, x=0, y=0, z=-1, d=6):
        return rounded_box(w, h, d, r).translate([x, y, z])

    profile = _rect(80, 28.6, .9) - _aperture(larger_usb)
    for x in VENT_X:
        profile -= _rect(2.6, 6.5, .8, x, 7.7)
    base = profile.extrude(.8)
    lattice = _grille(False, larger_usb)[0].extrude(1.4).translate([0, 0, .8])
    plate = _port_strip().extrude(1.2).translate([0, 0, .8])
    for x in (-27, -23, -16, -12, -8, 0):
        plate -= box(2.5, 6.4, 1.2, x, -4.1)
        plate += box(.7, 4, .3, x, -4.1, .8, .7)
    plate -= md.CrossSection([[[-4, 2], [-4, -.8], [-2.7, -2], [2.7, -2],
                               [4, -.8], [4, 2]]]).extrude(4).translate([7, -4.1, 0])
    plate += box(5.8, .65, .2, 7, -4.1, .8, .7)
    plate -= box(8.3, 5.3, .4, 17, -4.7) + box(4.7, 1.7, .2, 17, -1.8)
    for j in range(6):
        plate += box(.45, 1.4, .1, 14.5 + j, -6, .8, .6)
    plate -= box(8.3, 6, .55, 27, -4.1)
    plate += box(6.4, .85, .25, 27, -4.1, .8, .7)
    plate -= box(3.4, 6, 1.6, -33, -5)
    button = box(2.6, 5.3, 1.25, -33, -5, .8, 1.2)
    dot = pin(.9, .4).translate([-33, -.1, 1.6])
    bore = pin(.9, 2).translate([-33, -.1, 0])
    base = base - bore - vent_paths()
    plate -= bore
    return [('Power lens', 'lime', dot), ('Backing', 'charcoal', base),
            ('Cellular grille', 'gold', lattice), ('Port trim', 'sand', plate),
            ('Button', 'charcoal', button)]
