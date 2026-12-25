"""Spark 7.6: open ESP cradle and removable, side-printed snap keys.

All positions are in assembled shell coordinates, millimetres. The only
flexures are loose parts printed lying on their sides, not the silk shell.
The model checks nominal envelopes and kinematics, not force or creep.
"""
import model as m
from model import (box, rounded_box, pin, extrude_yz, FLOOR_T, esp_parts,
                   m3d, manifold_to_trimesh)

FRONT = -19.15
REAR = 35.55
SIDE = 13.40
PLAY = .32
TOP = 21.20
JEWEL_Y = -31.80
KEY_W = 2.4
# Each tuple identifies a landing, x/y of its PCB-side face, and rotation
# from local +Y (away from electronics). The taller toes bear on two
# unpopulated 2.4 x 2.2 mm edge strips on the driver PCB.
SITES = [
    ('ESP left',    0, FRONT, 180, False),
    ('ESP right',  24, FRONT, 180, False),
    ('Capacitor', -21.3, -13,  90, False),
    ('Driver front', -23, -1.8, 180, True),
    ('Driver rear',   -9, 23.8,   0, True),
]


def _move(part, site):
    _, x, y, turn, _ = site
    # Keep the same replaceable key as the capacitor. Lower only the ESP
    # landings to give .30 mm PCB headroom, matching the lid's USB stop.
    return part.rotate([0, 0, turn]).translate([x, y, TOP-(.50 if site[0].startswith('ESP') else 0)])


def _key(long_toe=False, flex=0):
    """One profile, with either a flat toe or a dropped driver toe.

    Rigid locator runs in a 1.6 mm open slot. Outer spring rides over a
    0.60 mm detent; reverse slope permits release by pulling straight up.
    The optional deformation is a geometric fit surrogate for testing.
    """
    face = -14.35 if long_toe else 0
    p = [(-2.5,face+.3),(-2.2,face),(-.9,face),(-.6,face+.3),
         (-.6,.35),(-.25,0),(1.1,0),(1.4,-.3),(1.4,-14.1),
         (1.7,-14.4),(2.1,-14.4),(2.4,-14.1),(2.4,-.25),
         (2.65,0),(4.15,0),(4.4,-.25)]
    if not long_toe:
        p = [(-2.5,.3),(-2.2,0)] + p[6:]
    # Cubic cantilever proxy for the spring tip's travel. Include intermediate
    # stations only in a flex test; production edges remain straight.
    spring = [(4.4,-10.6),(3.5,-11.5),(3.5,-11.9),
              (4.6,-13.3),(5.15,-13.3),(5.4,-13.05)]
    if flex:
        spring = ([(4.4,-i) for i in range(1,11)] + spring +
                  [(5.4,-i) for i in range(13,0,-1)])
        def bend(y,z):
            t = min(1.,-z/11.5)
            return (y+flex*t*t*(3-t)/2,z)
        spring = [bend(*pair) for pair in spring]
    p += spring + [(5.4,1.25),(5.05,1.6),(-2.15,1.6),(-2.5,1.25)]
    return extrude_yz(p,0,KEY_W)


def _landing(esp=False):
    """Open-bottomed U-channel above the floor with two rigid side cheeks."""
    z0 = FLOOR_T - TOP
    # Shoulder ends at Y4.1; recess floor at Y3.2 for a Y3.5 catch.
    # Equal ramps above and below the notch avoid unsupported hook ledges.
    p = [(0,z0),(4.1,z0),(4.1,-13.3),(3.2,-12.4),
         (3.2,-11.35),(4.1,-10.45),(4.1,-.55),(3.55,0),
         (2.9,0),(2.7,-.2),(2.7,-15.4),(1.1,-15.4),
         (1.1,-.2),(.9,0),(.50,0),(0,-.50)]
    if esp:
        # Keep the 45-degree release ramp and trim nominal lash by .2.
        p[4:6]=[(3.2,-11.55),(4.1,-10.65)]
    body = extrude_yz(p,0,4.4)
    for sign in (-1,1):
        body += box(1.5,2.2,0,3.0,z0,0).scale([sign,1,1])
    return body


def extra_parts():
    """Black keys in support-free print orientation, one STL per instance."""
    parts = []
    for name, _, _, _, long_toe in SITES:
        k = _key(long_toe).rotate([0,90,0]).translate([0,0,KEY_W/2])
        parts.append((name+' key','charcoal',k))
    return parts


def placed_extras():
    return [(s[0]+' key','charcoal',_move(_key(s[-1]),s)) for s in SITES]


def driver_mock():
    """20 x 25 x 1.6 PCB, total 9 mm; reserve two bare 3.6 x 2.8 pads."""
    pcb = rounded_box(20,25,1.6,.5).translate([-16,11,4.8])
    populated = rounded_box(20,25,7.4,.5).translate([-16,11,6.4])
    for site in SITES[-2:]:
        populated -= _move(box(-1.8,1.8,-3.1,0,-16,0),site)
    return pcb + populated


def esp_gauge(shell):
    """Reduced shell for checking the actual PCB, boot and two black keys.
    Includes the real rear slot with shortened panel rails added at its sides.
    """
    keep = box(-4.3,28.3,-23.7,41.4,0,29)+box(-5.8,29.8,35.0,41.4,0,29)
    gauge = shell ^ keep
    for sign in (-1,1):
        gauge += m.side_part(box(16.4,17.8,37.35,41.30,0,28.6),sign)
        gauge += m.side_part(box(14,17.8,40.2,41.3,0,28.6),sign)
    return gauge.translate([-12,-8,0])


def key_gauge():
    """Single silk landing with base for checking one short key."""
    return (_landing().translate([0,-2,TOP]) + rounded_box(12,12,2.8,1))


def _rail(side):
    # The long bridged arch is replaced by two discrete bearing pads per
    # side; no roofs over the wire bundle. Keep the RF end open across X.
    x = 12+side*7
    pad = rounded_box(3,8,16,.85).translate([x,-12.5,FLOOR_T])
    pad += rounded_box(3,12,16,.85).translate([x,25.5,FLOOR_T])
    # The outer faces reference the INSIDE of both nominal 2.54 mm plastic
    # shrouds. A 45-degree entry guides them without trapping the PCB.
    edge = 11.43 - 1.27 - PLAY
    loc = m.CS([[(6.8,2.8),(edge,2.8),(edge,14.6),
                 (edge-1.55,16.15),(6.8,16.15)]]).extrude(5.0)
    pad += loc.rotate([90,0,0]).scale([side,1,1]).translate([12,25.5,0])
    return pad


def _driver():
    # Four chamfered corners; open sides leave the solder pads and leads
    # accessible. Window under the board maintains 2 mm solder relief.
    frame = rounded_box(23,28,5.4,1.6).translate([-16,11,2.8])
    frame -= rounded_box(20.6,25.6,5,.6).translate([-16,11,4.8])
    frame -= rounded_box(16,21,7,1).translate([-16,11,2.6])
    frame -= box(-21,-11,-4,26,4.8,10)
    frame -= box(-29,-3,4,18,4.8,10)
    for s in SITES[-2:]:
        frame -= _move(box(-2.3,2.3,0,3,-20,1),s)
    return frame


def _capacitor():
    # Open the lead slot all the way down to the floor, including the
    # annular shoulder. The single keeper touches only the outside edge.
    collar = (pin(6.5,9)-pin(5.3,10)) + (pin(5.5,2)-pin(3.4,3))
    collar -= box(-2.3,2.3,0,8,-1,10)
    return collar.translate([-16,-13,FLOOR_T])


def modify_shell(shell):
    """Apply to the v7.5 shell before adding anything inside its ESP bay."""
    for side in (-1,1):
        x = 12+side*7
        shell -= box(x-1.6,x+1.6,-18.7,32.7,2.8,19.1)
        shell -= m.side_part(box(10.25,15.55,-23.95,-13,2.8,22),side)
        shell += _rail(side)
        # Flared, positive lateral stops. Unlike a roof they allow a
        # pre-wired board to descend without tilting past the Jewel leads.
        shell += m.side_part(m.guide(FRONT-3.8,-13.15),side)
        # Wider seat for the Twin Jewel, 0.3 mm both faces at nominal.
        # The high inboard pads retain the backs outside the solder rows.
        shell -= box(20.9,26.2,-27.58,-24.3,2.8,10.5).scale([side,1,1])
        shell += rounded_box(1.45,1.9,9,.35).translate([side*25.475,-26.75,2.8])
        for x in (5.6,18.5):
            shell += rounded_box(3.4,1.5,15,.4).translate([side*x,-24.75,2.8])
    shell -= box(-27.6,-4.4,-3.1,25.1,2.8,8.4)
    shell -= box(-22.6,-9.4,-19.6,-6.4,2.8,8.4)
    shell += _driver() + _capacitor()
    for s in SITES:
        shell += _move(_landing(s[0].startswith('ESP')),s)
    return shell


def check(shell):
    """Check completed shell against nominal moving hardware (no file writes)."""
    import panels
    import jewel76 as j
    from lamps76 import downlights
    import numpy as np

    def clear(part, other, label):
        clash = part ^ other
        assert abs(clash.volume()) < 1e-6, (label,clash.volume(),clash.bounding_box())

    def combine(parts):
        return m3d.Manifold.batch_boolean(list(parts),m3d.OpType.Add)

    def rise(p):
        return (p + p.translate([0,0,32])).hull()

    # Swept hull for each convex ESP component, over the full nominal
    # side/end play and all insertion heights. Long boards sit slightly
    # forward of centre: the 54.2 mm variant must NOT use y=8.50 blindly.
    poses = []
    for length in (53.5,54.2):
        for dx in (-PLAY,PLAY):
            for front in (FRONT, REAR-length):
                dy = front + length/2 - 8.5
                poses.append([p.translate([dx,dy,0]) for p in esp_parts(26,length)])
    envelopes = [m3d.Manifold.batch_hull(group) for group in zip(*poses)]
    for i,p in enumerate(envelopes):
        clear(rise(p),shell,('ESP drop',i))
    esp = combine(envelopes)
    gauge = esp_gauge(shell)
    for _,_,part in extra_parts()+j.print_parts()+[('gauge','sand',gauge)]:
        t = manifold_to_trimesh(part)
        assert t.body_count==1 and t.is_volume

    # Gauge frame, alignment and boot envelope; the cable shell is
    # referenced to the nominal port axis, not the grille's outer edge.
    for big in (False,True):
        trim = panels.usb_gauge(big).rotate([90,0,180]).translate(
            [0,m.BACK+.225-8,15.1])
        clear(rise(trim),gauge,'panel gauge insertion')
        plug = panels.plug_mock(big)
        sweep = (plug.translate([-PLAY,-.30,0])+plug.translate([PLAY,-.30,0])).hull()
        clear(sweep,shell,'USB body')
        clear(sweep.translate([-12,-8,0]),gauge+trim,'USB gauge')

    # The fully populated mock includes intentional bare areas for the long
    # toes. Test a blank board envelope separately for the insertion path.
    driver = driver_mock()
    capacitor = pin(5,16).translate([-16,-13,4.8])
    clear(rise(driver),shell,'driver drop')
    clear(rise(capacitor),shell,'capacitor drop')
    cassette = j.installed_parts()[0][2]
    lights = downlights()
    boards = j.mocks()
    # Restore a conservative 5.2 mm wide core of the actual 6.4 mm notch
    # in the convex sweep. Its rounded root ends at z=6.8.
    notch = box(-2.6,2.6,-33,-25,0,6.75)
    assert abs((notch^cassette).volume()) < 1e-6
    clear(rise(cassette)-notch,shell,'Jewel carrier drop')
    for p in boards:
        clear(rise(p),shell,'Jewel drop')
    # Preserve the lower notch instead of taking a convex hull through it.
    for lamp in lights:
        clear(cassette,rise(lamp.translate([0,0,-32])),'Jewel vs floor LED')
    for p in boards[::12]:
        assert (p.translate([0,-.1,0])^cassette).volume()>.01
        assert (p.translate([0,.55,0])^shell).volume()>.01
    assert (cassette.translate([0,-.5,0])^shell).volume()>.01
    assert (cassette.translate([0,.5,0])^shell).volume()>.01

    hardware = combine([esp,driver,capacitor,cassette]+boards+lights)
    # Conservative narrow route from just outside the driver tray,
    # beneath the longest connector mock.
    # A deeper plug or thick insulation needs its own fit check.
    bundle = box(-4.4,28,5,8,2.95,4.15)
    clear(bundle,hardware,'lead route vs hardware')
    clear(bundle,shell,'lead route vs shell')
    for site in SITES:
        key = _move(_key(site[-1]),site)
        # Relaxed hook resists lifting. Rigid locating blade enters first.
        assert (key.translate([0,0,1.2])^shell).volume()>.05
        for h in np.linspace(0,22,221):
            flex = max(0,min(.68,h,12.7-h))
            part = _move(_key(site[-1],flex),site).translate([0,0,h])
            clear(part,hardware,('key vs hardware',site[0],h))
            clear(part,shell,('key sweep',site[0],h))
    print('ESP full-play straight drop, driver/cap/Jewel paths, 5 key sweeps, '
          '3 x 1.2 wire route and both centred plug gauges clear')


if __name__ == '__main__':
    import locks76, lamps76, base76
    shell = modify_shell(locks76.rebuild(m.build_chassis()[0][2]))
    check(lamps76.modify_shell(base76.modify_shell(shell)))
