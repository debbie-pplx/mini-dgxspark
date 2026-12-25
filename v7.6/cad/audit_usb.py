"""USB insertion regression. All dimensions in mm, no claims about actual cables.

The boot front is conservatively allowed all the way to the jack face.
The smaller mating tip is bounded by the same envelope up to that face;
electrical engagement inside the jack must be compared on real hardware.
"""
from itertools import product
import model as m
import electronics76 as e
import panels as p
import lid76 as l
import locks76 as locks
from manifold3d import Manifold

def boot(spec, start, extra=0.):
    w,h,r=spec
    return m.rounded_box(w+2*extra,h+2*extra,26,r+extra).rotate(
        [-90,0,0]).translate([12,start,m.USBC_Z])

def sweep(shape,dx,dz):
    return Manifold.batch_hull([shape.translate([x,0,z])
                                for x,z in product((-dx,dx),dz)])

def check():
    body=e.modify_shell(locks.rebuild(m.build_chassis()[0][2]))
    top=locks.rebuild(l.lid()[0][2],True).rotate([0,180,0]).translate([0,0,30.4])
    # Fore-aft and width extremes from the controller's hard stops.
    faces=[]
    for length in (53.5,54.2):
        for front in (e.FRONT,e.REAR-length):
            jack=m.esp_parts(26,length)[1].translate([0,front+length/2-8.5,0])
            bounds=jack.bounding_box()
            assert abs((bounds[2]+bounds[5])/2-m.USBC_Z)<1e-6
            faces.append(bounds[4])
            assert abs((sweep(jack,e.PLAY,(0,.30))^top).volume())<1e-6
            assert (jack.translate([0,0,.31])^top).volume()>.01
    lo,hi=min(faces),max(faces)
    assert abs(lo-35.85)<1e-6 and abs(hi-37.05)<1e-6
    print('Jack face Y %.2f..%.2f; stand-in boot needs %.2f..%.2f mm access; '
          'minimum jack-to-panel gap %.2f'%(lo,hi,m.BACK+2.2-hi,m.B_LIP-lo,m.BACK-hi))
    for wide,aligned,free in [(False,(11.4,5.8,1.4),(10.4,5.2,1.2)),
                              (True,(12.2,6.6,1.8),(11.2,5.8,1.4))]:
        strip=p.usb_gauge(wide).rotate([90,0,180]).translate([12,37.775,15.1])
        rear=[x.rotate([90,0,180]).translate([0,37.775,15.1]) for _,_,x in p.rear(wide)]
        # A 32 mm test strip has +/-0.40 of travel versus +/-0.38 on the fascia.
        # Use the larger value. Panel rise and board rise act in opposite senses.
        # The open gauge lacks the lid stop: keep both parts seated during testing.
        def excess(spec,dx,dz,pad):
            s=sweep(boot(spec,lo,pad),dx,dz)
            return [(s^part).volume() for part in [strip,*rear]]
        assert max(excess(free,e.PLAY+.40,(-.32,.30),.10))<1e-6
        assert max(excess(aligned,.15,(-.15,.15),.10))<1e-6
        worst=excess(aligned,e.PLAY+.38,(-.32,.30),0.)
        assert worst[0]>.01 and sum(worst[1:])>.01
        for spec in [aligned,free]:
            s=sweep(boot(spec,lo),e.PLAY,(0,.30))
            for obstacle in [body,top,e.esp_gauge(body).translate([12,8,0])]:
                assert abs((s^obstacle).volume())<1e-6
        print('Wide' if wide else 'Compact','free',free,'centered',aligned,
              'pass +0.10 radial allowance at aperture; alignment matters')

if __name__=='__main__':check()
