"""Side-load 4 x 2 mm disc pockets. Z measures from the print bed on both parts.
Only the entrance ribs should yield. The bridge, not friction, reacts axial pull.
Fit the coupon before attempting a build; this is a prototype, not a safety latch.
"""
from model import box, pin, corner_sites, rounded_box, m3d
ROOF=.48
DEPTH=2.34
GATE=3.94
LID_GATE=3.89
LID_END=4.60
BODY_END=25.60

def pocket(gate=GATE):
    # Local +Y is from the magnet centre toward the interior.
    bottom=-ROOF-DEPTH
    outline=[(-2.18,-2.18),(2.18,-2.18),(2.18,1.12),(gate/2,1.82),
             (2.18,2.68),(2.18,5),(-2.18,5),(-2.18,2.68),
             (-gate/2,1.82),(-2.18,1.12)]
    return m3d.CrossSection([outline]).extrude(DEPTH).translate([0,0,bottom])

def rebuild(solid,lid=False,gate=None):
    if gate is None:gate=LID_GATE if lid else GATE
    for a,b,x,y,ywall in corner_sites():
        if lid:x=-x
        z=LID_END if lid else BODY_END
        # Fill legacy round holes without adding a skin to the outer faces.
        if lid:
            fill=rounded_box(6.0,6.0,z-1.8,1.2).translate([x,y,1.8])
        else:
            fill=box(x-3.2,x+3.2,y-3.2,y+3.2,22.6,z)
        solid+=fill
        if lid:
            # Load from the nearest outside edge with the lid removed.
            # The case wall blocks lateral release once closed. Cover the
            # matching body's inward mouth with a separate integral fence.
            solid-=pocket(gate).rotate([0,0,90*a]).translate([x,y,z])
            fence=rounded_box(3.4,1.2,5.7,.30).translate([x,y-b*4.20,1.7])
            solid+=fence
        else:
            solid-=pocket(gate).scale([1,-b,1]).translate([x,y,z])
    return solid

def discs(play=0):
    assert 0<=play<=DEPTH-2+1e-6
    return [pin(2,2).translate([x,y,z]) for _,_,x,y,_ in corner_sites()
            for z in (BODY_END-ROOF-2-play,30.4-LID_END+ROOF+play)]

def test():
    from model import build_chassis
    from lid76 import lid
    for top,part,z in [(False,build_chassis()[0][2],BODY_END),(True,lid()[0][2],LID_END)]:
        s=rebuild(part,top)
        for a,b,x,y,_ in corner_sites():
            if top:x=-x
            for offset in (0,.34):
                d=pin(2,2).translate([x,y,z-ROOF-2-offset])
                assert abs((s^d).volume())<1e-6
                assert (s^d.translate([0,0,.46])).volume()>.9
            # Ignore compressible ribs only; sweep of free disc must fit throat
            # except at the small local retention nibs.
            sweep=box(-2,2,-2,9,z-ROOF-2-.17,z-ROOF-.17)
            sweep=(sweep.rotate([0,0,90*a]) if top else sweep.scale([1,-b,1])).translate([x,y,0])
            clash=sweep^s
            assert clash.volume()<.09,(top,x,y,clash.volume(),clash.bounding_box())
            free=box(-1.93,1.93,-2,9,z-ROOF-2-.17,z-ROOF-.17)
            free=(free.rotate([0,0,90*a]) if top else free.scale([1,-b,1])).translate([x,y,0])
            assert abs((s^free).volume())<1e-6
        print('captured pockets',top, 'nominal axial separation 1.16 mm, test physical pull')

def check_closure(shell,top):
    """Assembly, not force. Lid is in closed coordinates, shell at Z=0."""
    from itertools import product
    for dx,dy in product((-.15,.15),repeat=2):
        lid=top.translate([dx,dy,0])
        for z in (0,.15,.4,1.,1.8,2.8,3.5,4.6,5.6):
            assert abs((shell^lid.translate([0,0,z])).volume())<1e-6
        for a,b,x,y,_ in corner_sites():
            # Even at maximum pocket depth and side play, the other part
            # stops a sliding disc before its centre passes the entrance.
            for side in (-.18,.18):
                body_disc=pin(2,2).translate([x+side,y-b*1.82,BODY_END-ROOF-DEPTH])
                lid_disc=pin(2,2).translate([x+dx+a*1.82,y+dy+side,30.4-LID_END+ROOF+DEPTH-2])
                assert (body_disc^lid).volume()>.005
                assert (lid_disc^shell).volume()>.005
    print('Lid lift and closed cross-stops: four XY limits, both lateral disc limits')

if __name__=='__main__':test()
