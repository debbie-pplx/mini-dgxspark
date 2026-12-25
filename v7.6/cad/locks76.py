"""Side-load 4 x 2 mm disc pockets. Z measures from the print bed on both parts.
Only the entrance ribs should yield. The bridge, not friction, reacts axial pull.
Fit the coupon before attempting a build; this is a prototype, not a safety latch.
"""
from model import box, pin, corner_sites, rounded_box, m3d
ROOF=.48
DEPTH=2.34
GATE=3.94
LID_END=4.60
BODY_END=25.60

def pocket(gate=GATE):
    # Local +Y is from the magnet centre toward the interior.
    bottom=-ROOF-DEPTH
    outline=[(-2.18,-2.18),(2.18,-2.18),(2.18,1.12),(gate/2,1.82),
             (2.18,2.68),(2.18,5),(-2.18,5),(-2.18,2.68),
             (-gate/2,1.82),(-2.18,1.12)]
    return m3d.CrossSection([outline]).extrude(DEPTH).translate([0,0,bottom])

def rebuild(solid,lid=False,gate=GATE):
    for a,b,x,y,ywall in corner_sites():
        if lid:x=-x
        z=LID_END if lid else BODY_END
        # Fill legacy round holes without adding a skin to the outer faces.
        if lid:
            fill=rounded_box(6.0,6.0,z-1.8,1.2).translate([x,y,1.8])
        else:
            fill=box(x-3.2,x+3.2,y-3.2,y+3.2,22.6,z)
        solid+=fill
        solid-=pocket(gate).scale([1,-b,1]).translate([x,y,z])
    return solid

def discs(play=0):
    assert 0<=play<=DEPTH-2+1e-6
    return [pin(2,2).translate([x,y,z]) for _,_,x,y,_ in corner_sites()
            for z in (BODY_END-ROOF-2-play,30.4-LID_END+ROOF+play)]

def test():
    from model import build_chassis,lid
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
            sweep=box(x-2,x+2,-2,6,z-ROOF-2-.17,z-ROOF-.17).scale([1,-b,1]).translate([0,y,0])
            clash=sweep^s
            assert clash.volume()<.05,(top,x,y,clash.volume(),clash.bounding_box())
        print('captured pockets',top, 'nominal axial separation 1.16 mm, test physical pull')
if __name__=='__main__':test()
