"""Spark 7.6 underside, millimetres. No new hardware or loose lock parts.

Print the foot (ordinary black PLA) and halo flat as returned, keys/rims up.
The silk chassis prints floor down. Omit the v7.5 peg cuts from build_chassis.

Seat the halo around the foot with the flat lens against the ledge. Orient
the short end of the underside paddle toward the grille (its stem points
toward USB); the unequal key spacing also indexes the foot. With the chassis
unplugged, fit all four keys from below, offset 5 mm toward USB. Slide both
pieces together toward the grille until the tab returns into its pocket.
Check that the base cannot slide back. To open, press the paddle across the
underside from the large access cutout toward its nearby stop, slide toward
USB 5 mm and lift away. Do not pry the shells apart or force a tight fit.

Run python base76.py from the model directory for the CAD assembly checks.
These check ideal geometry, not printed fit, strength or fatigue life.
"""
from math import cos, pi, sin

import manifold3d as m


TRAVEL = 5.0
# Off-centre front key clears the capacitor. Rear pair clears the board rails.
KEYS = ((-5.5, -17.2), (12., -17.2), (-16., 9.), (12., 9.))
PAWL_Y = -5.7
FOOT_Z, HALO_Z = -4.6, -3.
PLAY = .30


def _rect(w, d, h, r):
    """Extrusion of a rounded rectangle, centred in XY, base at z=0."""
    corners = [(sx * (w/2-r), sy * (d/2-r), 0)
               for sx in (-1, 1) for sy in (-1, 1)]
    disk = m.CrossSection.circle(r, 48)
    return m.CrossSection.batch_hull([disk.translate((x, y))
                                      for x, y, _ in corners]).extrude(h)


def _block(x0, x1, y0, y1, z0, z1):
    return m.Manifold.cube((x1-x0, y1-y0, z1-z0)).translate((x0, y0, z0))


def _key(socket=False):
    # XZ dovetail, extruded along Y. Both parts grow without a horizontal
    # overhang. 0.90 mm of capture per side at nominal lateral alignment.
    s = 1.9 + (PLAY if socket else 0.)
    top = 3. if socket else 2.5
    a, b = (-2.1-PLAY, 2.1+TRAVEL+PLAY) if socket else (-2.1, 2.1)
    profile = [(-s, -.2), (s, -.2), (s, .9), (s+1.2, 2.1),
               (s+1.2, top), (-s-1.2, top), (-s-1.2, 2.1), (-s, .9)]
    rail = m.CrossSection([profile]).extrude(b-a).rotate((90, 0, 0))
    rail = rail.translate((0, b, 0))
    if socket:
        # Wider rear opening admits the whole head straight up.
        rail += _block(-s-1.2, s+1.2, TRAVEL-2.1-PLAY, b, -.2, top)
    return rail


def _relief():
    # Through-cut in the foot. Long XY cantilever, rounded root and a hard
    # sideways stop after 1.60 mm. No preload at either end of the slide.
    p = [(-9., -9.), (4.2, -9.), (4.2, -3.), (3.5, -2.3), (3.5, 19.8)]
    for side in (1, -1):
        for j in range(9):
            t = (8-j if side == 1 else j)*pi/16
            p.append((side*(2.1-1.3*cos(t)), 18.5+1.3*sin(t)))
        if side == 1:
            p.extend([(.8, -2.), (2.6, -3.8), (2.6, -7.8),
                      (-2.6, -7.8), (-2.6, -3.8), (-.8, -2.)])
    p.extend([(-3.5, 19.8), (-3.5, -2.3), (-4.2, -3.), (-9., -3.)])
    return m.CrossSection([p]).extrude(6.).translate((0, 0, -5.))


def _tooth():
    return _block(-1.8, 1.8, PAWL_Y-.9, PAWL_Y+.9, -.2, 1.8)


def _cam():
    # Leading edge of tooth rides the slope, then falls behind a square
    # shoulder. Release travel 1.05 mm nominal; 1.40 mm clears by .35 mm.
    outline = [(-2.15, -1.25), (3.8, -1.25), (3.8, 6.25),
               (-2.15, 6.25), (-2.15, 3.8), (-.75, 2.4),
               (-.75, 1.25), (-2.15, 1.25)]
    return m.CrossSection([outline]).extrude(3.2).translate((0, PAWL_Y, -.2))


def modify_shell(shell):
    """Apply once to the shell manifold, in assembly coordinates."""
    for x, y in KEYS:
        shell -= _key(True).translate((x, y, 0))
    return shell - _cam()


def foot():
    """Stand in print coordinates. Translate by FOOT_Z for assembly."""
    # 1.5 mm overlap on the diffuser lens; .2 mm vertical play. The upper
    # plinth locates its opening with .4 mm clearance on each side.
    f = _rect(53., 53., 1.4, 5.5).translate((0, -1.2, FOOT_Z))
    f += _rect(49.2, 49.2, 3.4, 3.6).translate((0, -1.2, -3.4))
    f -= _relief()
    f += _tooth()
    for x, y in KEYS:
        f += _key().translate((x, y, 0))
    return f.translate((0, 0, -FOOT_Z))


def diffuser():
    """Halo in print coordinates. Translate by HALO_Z for assembly."""
    lens = _rect(82., 82., .6, 12.)
    outside = _rect(82., 82., 3., 12.) - _rect(80., 80., 4., 11.)
    inside = _rect(52., 52., 3., 5.)
    return (lens + outside + inside - _rect(50., 50., 4., 4.)).translate((0, -1.2, 0))


def check(shell, lamps):
    """Use a finished chassis, no other printed parts required."""
    import numpy as np
    import trimesh

    f = foot().translate((0, 0, FOOT_Z))
    ring = diffuser().translate((0, 0, HALO_Z))
    for obj in (f, ring):
        mesh = obj.to_mesh()
        t = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts)
        assert t.is_volume and t.body_count == 1

    def clear(part, obstacle):
        clash = part ^ obstacle
        assert abs(clash.volume()) < 1e-6, (clash.bounding_box(), clash.volume())

    # Exact swept volumes of the protruding keys on entry and in the rails.
    # The flexible tooth is checked separately. Other surfaces at z<=0
    # cannot enter the chassis above z=0.
    for x, y in KEYS:
        key = _key().translate((x, y, 0))
        rear = key.translate((0, TRAVEL, 0))
        clear((rear + rear.translate((0, 0, -3.))).hull(), shell)
        # Hull of the entire dovetail would fill its undercuts. Sweep the
        # three convex Z bands separately instead.
        for lo, hi in ((-.2, .9), (.9, 2.1), (2.1, 2.5)):
            band = key ^ _block(x-4, x+4, y-3, y+3, lo, hi)
            clear((band + band.translate((0, TRAVEL, 0))).hull(), shell)
        assert (key.translate((0, 0, -.6)) ^ shell).volume() > .1
        assert (key.translate((0, -.6, 0)) ^ shell).volume() > .1

    # Sample insertion with automatic cam action and reverse with the tab
    # pressed. Test the relaxed tab cannot cross the reverse shoulder.
    for dy in np.linspace(0, TRAVEL, 101):
        flex = 0. if dy < .35 else min(1.4, max(0., 5.05-dy))
        for dx in (flex, 1.4):
            clear(_tooth().translate((dx, dy, 0)), shell)
    assert (_tooth().translate((0, .8, 0)) ^ shell).volume() > .1
    # Upper bound estimate for nominal in-plane beam strain; stress
    # concentrations and layer adhesion require a physical print test.
    print("Beam strain estimate at stop: %.2f%%" % (100*1.5*1.6*1.6/20.5**2))
    clear(f, ring)
    clear(f, shell)
    clear(ring, shell)
    assert (ring.translate((0, 0, -.5)) ^ f).volume() > 1.
    assert (ring.translate((0, 0, .5)) ^ shell).volume() > 1.
    # Sweep each vertical lamp in the moving assembly's frame, including
    # the straight entry. A convex hull is conservative for stepped lamps.
    for lamp in lamps:
        sweep = (lamp + lamp.translate((0, -TRAVEL, 0)) +
                 lamp.translate((0, -TRAVEL, 5.))).hull()
        clear(f, sweep)
        clear(ring, sweep)
    print("Base: keys, release, stops, halo capture and lamp sweep clear")


if __name__ == "__main__":
    from model import build_chassis, downlights
    check(modify_shell(build_chassis()[0][2]), downlights())
