"""Spark v7.6. Face-down lid, captive display and four identical loose keys.

All linear units mm. The lid and clips are already in their print attitudes.
Install with the lid OFF and face down: lower the PCB into the four corner
guides, then slide each fork from outside through the eye towards the PCB,
rib up. Its two noses spring out on the board side of the eye. Pull the rib
outwards to undo; the backs of the noses ramp out. Never pry on the glass.
"""
from model import (W, H, WIN_X, WIN_Y, GLASS_DX, HEADER_X, LID_TOP_T,
                   PCB_W, PCB_H, LID_NAME, SHIFT, SILL,
                   F_LIP, FRONT, BACK, B_LIP, CS, box, extrude_yz,
                   rounded_box, m3d, corner_sites, magnet_cut)


# Heights measured inwards from cosmetic face. These align to the nominal
# .20 initial / .12 subsequent layers. The glass relief is NOT the PCB seat.
RELIEF = .44
SEAT = 2.12
BACK_FACE = SEAT + 1.6
SLOT_FLOOR, SLOT_ROOF = 3.92, 5.84
KEY_T = 1.64
KEY_X = 28.8
INNER = PCB_H/2 + .35
OUTER = 22.1
SLOT_HALF = 2.65
END = PCB_W/2 + .35
SITES = [(sx*KEY_X, sy) for sx in (-1, 1) for sy in (-1, 1)]


def _eye():
    # A short through-bridge; the slot has no blind end or internal support.
    # Both side walls are 1.15 mm; lead-in provided by the fork, not the eye.
    body = rounded_box(7.6, OUTER-INNER, 6.92-1.7, .32).translate(
        [0, (INNER+OUTER)/2, 1.7])
    return body - box(-SLOT_HALF, SLOT_HALF, INNER-1, OUTER+1,
                      SLOT_FLOOR, SLOT_ROOF)


def _fork(deflection=0.0):
    """One in-plane flexure. Deflection used for the assembly sweep only."""
    # Hook flank clears the inner end of the eye before the stop meets
    # the outer end. 0.35 mm lateral motion per arm through a 5.3 mm eye.
    # Flex in the XY print plane, not across layer bonds. The two arms are
    # tied together behind the stop and each has a rounded inside root.
    contour = [(1.40, 14.95), (1.98, 14.95), (3.0, 16.51), (3.0, 16.71),
               (2.4, 17.52), (2.4, OUTER), (3.25, OUTER), (3.5, OUTER+.25),
               (3.5, 25.05), (3.15, 25.40), (0, 25.40), (0, 24.08),
               (.87, 24.08), (1.08, 24.03), (1.25, 23.92),
               (1.36, 23.75), (1.40, 23.55)]
    def bend(y):
        u = min(1., max(0., (23.55-y)/(23.55-16.71)))
        return deflection*u*u*(3-u)/2
    arm = CS([[(x-bend(y), y) for x,y in contour]]).extrude(KEY_T)
    grip = rounded_box(6.6, 1.16, 1.34, .35).translate([0, 24.74, KEY_T-.1])
    return arm + arm.mirror([1, 0, 0]) + grip


def display_key():
    """Print four of these flat, preferably Basic PLA, pull rib up."""
    return _fork().translate([0, -(25.4+14.95)/2, 0])


def display_keys(count=4):
    """Separate, individually placeable print groups, not merged into the lid."""
    return [('Display key '+str(i+1), 'charcoal', display_key()) for i in range(count)]


def installed_keys(sample=False, assembled=True, travel=0, flex=0, lift=0):
    """Four installed keys in chassis coordinates (or face-down if requested)."""
    y = 0 if sample else WIN_Y
    key = _fork(flex)
    keys = [key.scale([1, sy, 1]).translate([cx-WIN_X, y+sy*travel,
                                             SLOT_FLOOR+lift]) for cx,sy in SITES]
    if not assembled:
        return keys
    return [piece.rotate([0,180,0]).translate([0,0,H+LID_TOP_T]) for piece in keys]


def lid(sample=False):
    x, y = -WIN_X, 0 if sample else WIN_Y
    panel = (rounded_box(80, 50, LID_TOP_T, 2).translate([x,y,0]) if sample else
             rounded_box(W, 85, LID_TOP_T, 1.2).translate([0,-1.2,0]))
    panel -= rounded_box(49,24.2,5,.75).translate([x,y,-1])
    panel -= rounded_box(61.2,30.8,5,.5).translate([x-GLASS_DX,y,RELIEF])
    panel -= box(x+30,x+39.2,y-11.1,y+11.1,RELIEF,5)
    panel -= box(x-35.45,x-HEADER_X+2.4,y-11.6,y+11.6,RELIEF,5)
    if not sample:
        # v7.5 bosses, USB restraint, panel-edge rebates and lift notch.
        for _,_,cx,cy,_ in corner_sites():
            panel+=rounded_box(6,6,2.8,1.2).translate([-cx,cy,LID_TOP_T])
            panel-=magnet_cut().translate([-cx,cy,2.4])
        panel+=m3d.Manifold.hull(rounded_box(9,5,.1,.8).translate([-12,31.6-SHIFT,LID_TOP_T-.1])+rounded_box(6,3.4,5.4-SILL,.8).translate([-12,31.6-SHIFT,LID_TOP_T]))
        for lo,hi in [(F_LIP,FRONT),(BACK,B_LIP)]:
            panel-=box(-40.95,40.95,lo-.55,hi+.55,.68,2.1)
        panel-=extrude_yz([(39.2,.92),(42,.92),(42,2),(38.6,2)],0,26)

    eye = _eye()
    # Shallow ledges under exposed PCB margins. The four L-stops keep
    # the flex bend away from the side wall without enclosing the cable.
    pad = rounded_box(10.0,2.4,SEAT-1.7,.25).translate([29.8,16.8,1.7])
    corner = (box(END,39.2,12.0,19.3,1.7,3.68) +
              box(33.5,39.2,INNER,19.3,1.7,3.68))
    for cx,sy in SITES:
        panel += eye.scale([1,sy,1]).translate([x+cx,y,0])
        panel += (pad+corner).scale([1 if cx>0 else -1,sy,1]).translate([x,y,0])
    return [('Fit gauge' if sample else LID_NAME,'sand',panel)]


def screen_parts(x=0, y=WIN_Y, top=H+LID_TOP_T, lift=0):
    """Assembled envelope. A low-profile downward connection is required.

    Component zones reflect the Inland board photo rather than a solid slab
    through bare PCB. Exact component, tail and glass heights need a dry fit.
    lift measures PCB travel away from the glass relief, towards the keys.
    """
    def b(x0,x1,y0,y1,z0,z1):
        return box(x+x0,x+x1,y+y0,y+y1,top-lift-z1,top-lift-z0)
    hx,hy = PCB_W/2,PCB_H/2
    p,q = SEAT,BACK_FACE
    return [
        b(GLASS_DX-29.6,GLASS_DX+29.6,-14.6,14.6,p-1.35,p-.25),
        b(-hx,hx,-hy,hy,p,q),
        b(-hx-.4,-32.3,-8.9,9.4,p-1.25,p-.05),           # FPC bend
        b(HEADER_X-1.2,34.5,-10.3,10.3,p-1.25,p),         # solder tails
        b(-36.5,-30.8,-10.9,10.9,q,q+2.05),              # ribbon latch
        b(-22,1,-14.5,0,q,q+2.05),                       # power / driver
        b(-22,-6,6,14.8,q,q+1.4),                        # discretes
        b(-5,20,10.7,hy+.95,q,q+1.95),                   # slide switches
        b(20.5,27.8,-11,12,q,q+1.6),                     # header circuits
        b(29.6,37,-10.6,10.6,q,q+15.95)]                 # low-profile exit


def check():
    """Nominal travel and interference checks; no strength or force claims."""
    from model import manifold_to_trimesh
    from itertools import product
    def clear(a,b):
        c = a ^ b
        assert abs(c.volume()) < 1e-6, (c.volume(),c.bounding_box())

    slop = SLOT_ROOF - SLOT_FLOOR - KEY_T
    travel = SLOT_FLOOR - BACK_FACE + slop
    for sample in [True,False]:
        part = lid(sample)[0][2]
        for piece in (part,display_key()):
            mesh = manifold_to_trimesh(piece)
            assert mesh.is_volume and mesh.body_count == 1
        # Sweep each arm through the eye in print coordinates. Outward
        # translation of the undeformed part must be blocked by the barbs.
        seated = installed_keys(sample,False)
        compressed = installed_keys(sample,False,flex=.4)
        for (_,sy),key,bent in zip(SITES,seated,compressed):
            clear(part,key)
            assert (part ^ key.translate([0,sy,0])).volume() > .1
            assert (part ^ key.translate([0,-sy*.2,0])).volume() > .1
            for i in range(91):
                clear(part,bent.translate([0,sy*i*.1,0]))
        top = part.rotate([0,180,0]).translate([0,0,H+LID_TOP_T])
        for dx,dy in product([-.35,0,.35],repeat=2):
            s = screen_parts(x=dx,y=dy+(0 if sample else WIN_Y))
            for obj in s:
                # Straight drop, no keys fitted. Boxes extruded to cover
                # every insertion height, including the PCB's service play.
                a,b,c,d,e,f = obj.bounding_box()
                clear(box(a,d,b,e,c-9,f),top)
            glass,pcb = s[:2]
            clear(glass.translate([0,0,.30]),top)
            assert (pcb.translate([0,0,.08]) ^ top).volume() > 1
            for key in installed_keys(sample,lift=slop):
                for obj in s:
                    clear(obj.translate([0,0,-travel]),key)
                assert (pcb.translate([0,0,-travel-.08]) ^ key).volume() > .1
    print('Display: 2 lids, 4 x 91 fork steps each, XY ±0.35,',
          'depth travel %.2f mm; glass air %.2f mm.' % (travel,SEAT-1.35-RELIEF))


if __name__ == '__main__':
    check()
