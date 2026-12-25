"""Cross-check electronic envelopes, display service motion and routing.

All limits are nominal CAD assumptions. A connector envelope is not a
measurement of populated hardware or a model of wire bending stiffness.
"""
from itertools import product
import model as m, lid76 as l, locks76 as k, electronics76 as e
import lamps76 as lamps, base76 as b, jewel76 as j

def clear(a,b,label):
    clash=a^b
    assert abs(clash.volume())<1e-6,(label,clash.volume(),clash.bounding_box())

def check():
    shell=lamps.modify_shell(b.modify_shell(e.modify_shell(k.rebuild(m.build_chassis()[0][2]))))
    top=k.rebuild(l.lid()[0][2],True).rotate([0,180,0]).translate([0,0,30.4])
    fixed=[shell,e.driver_mock(),m.pin(5,16).translate([-16,-13,4.8]),
           j.installed_parts()[0][2],*j.mocks(),*lamps.downlights(),
           *[x for _,_,x in e.placed_extras()]]
    # Parallel screen translations: include the full .35 guide travel,
    # another .15 of lid alignment in each axis and .48 vertical play.
    moving=[]
    for i,p in enumerate(l.screen_parts()):
        x,y,z,X,Y,Z=p.bounding_box()
        moving.append(m.box(x-.5,X+.5,y-.5,Y+.5,z-.48,Z+25))
        for n,q in enumerate(fixed):
            clear(moving[-1],q,('display lift',i,n))

    # Maximum parallel board rise is .30 at the USB restraint. Also check
    # .55 at the shield for nominal front catch lash (not simultaneous
    # extreme catch translation, tilt, socket deformation or printing error).
    poses=[]
    for length,dx in product((53.5,54.2),(-e.PLAY,e.PLAY)):
        for front in (e.FRONT,e.REAR-length):
            poses.append([p.translate([dx,front+length/2-8.5,0])
                          for p in m.esp_parts(26,length)])
    ctrl=[]
    for n,group in enumerate(zip(*poses)):
        swept=m.m3d.Manifold.batch_hull(group)
        ctrl.append(swept)
        for i,q in enumerate(moving):
            clear((swept+swept.translate([0,0,.55])).hull(),q,('ESP/display',n,i))
        for i,q in enumerate(fixed[1:]):
            clear((swept+swept.translate([0,0,.30])).hull(),q,('ESP drop end',n,i))
    # A flat under-board run and a separate vertical space beside the
    # controller. These are available volumes, not a wiring pinout.
    run=m.box(-4.4,29.5,5,8,2.95,4.15)
    bay=m.box(28,33,-14,19,3.0,10.20)
    for i,q in enumerate(fixed+ctrl+moving+[top]+l.installed_keys()):
        clear(run,q,('underboard run',i))
        clear(bay,q,('wire bay',i))
    # Ensure the new lid fences don't block fork installation or withdrawal.
    for step in range(91):
        for fork in l.installed_keys(travel=step/10,flex=.4):
            clear(fork,top,('display key',step))
    print('Display lift, ESP extremes, four fork paths, flat routing and right bay clear')
if __name__=='__main__':check()
