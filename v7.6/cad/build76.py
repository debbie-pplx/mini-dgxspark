"""Run from this directory. No legacy build steps."""
import json, numpy as np
from pathlib import Path
import model as m, base76 as b, electronics76 as e, lid76 as l
import lamps76 as led, locks76 as locks, panels as p, testplate
from itertools import combinations

def clear(name,a,other,c):
    overlap=a^c
    assert abs(overlap.volume())<1e-5,(name,other,overlap.volume(),overlap.bounding_box())

def build():
    shell=led.modify_shell(b.modify_shell(e.modify_shell(locks.rebuild(m.build_chassis()[0][2]))))
    lid=locks.rebuild(l.lid()[0][2],True)
    top=lid.rotate([0,180,0]).translate([0,0,30.4])
    locks.check_closure(shell,top)
    fixed={'Shell':shell,'Gold lid':top,'Stand':b.foot().translate([0,0,-4.6]),
           'Halo':b.diffuser().translate([0,0,-3])}
    black=[('Stand','charcoal',b.foot())]+e.extra_parts()+l.display_keys()
    for n,k,x in e.placed_extras():fixed[n]=x
    for i,x in enumerate(l.installed_keys()):fixed['Display key '+str(i+1)]=x
    hw={}
    def add(label,items):
        for i,x in enumerate(items):hw[label+str(i)]=x
    add('Screen',l.screen_parts())
    add('ESP',m.esp_parts(26,54))
    add('Magnet',locks.discs())
    add('Lamp',led.downlights())
    hw.update(Driver=e.driver_mock(),Cap=m.pin(5,16).translate([-16,-13,4.8]))
    if Path('jewel76.py').exists():
        import jewel76 as j
        black+=j.print_parts()
        for n,k,x in j.installed_parts():fixed[n]=x
        add('Jewel',j.mocks())
    else:raise RuntimeError('Missing jewel76.py')
    for i,(lo,hi,t,group) in enumerate([(m.F_LIP,m.FRONT,4.6,p.build_front_grille()),(m.BACK,m.B_LIP,2.2,p.rear())]):
        y=(lo+hi-t)/2
        swept=m.box(-40.25,40.25,y-.16,y+t+.16,m.SILL,61)
        for name,obj in (fixed|hw).items():
            if name!='Gold lid':clear('slide',swept,name,obj)
        seated=m.box(-m.HALF,m.HALF,lo,hi,m.SILL,m.SILL+28.6)
        clear('seat',seated,'top',top)
        for dz,x in [(-.2,shell),(.5,top)]:assert (seated.translate([0,0,dz])^x).volume()>1
        for name,k,x in group:
            fixed[name]=x.rotate([90,0,180*i]).translate([0,y if i else y+t,15.1])
    for (n,a),(o,c) in combinations((fixed|hw).items(),2):clear(n,a,o,c)
    for n,a in fixed.items():
        clear(n,a,'plug',p.plug_mock())
        clear(n,a,'air',m.vent_paths().rotate([90,0,180]).translate([0,m.BACK+.225,15.1]))
    bounds=np.array([x.bounding_box() for x in fixed.values()])
    assert np.allclose(bounds[:,3:].max(0)-bounds[:,:3].min(0),[85,85,35])
    print('Checked',len(fixed),'printed regions and',len(hw),'hardware envelopes, USB sweep, panel insertion and 85 x 85 x 35')
    led.check(shell)
    b.check(shell,led.downlights(True))
    def stl(n,x,k):
        t=m.manifold_to_trimesh(x)
        assert t.is_volume and t.body_count==1,(n,t.body_count,t.is_volume)
        assert abs(t.bounds[0,2])<1e-5,n
        t.export(n+'.stl')
        return [n+'.stl',k]
    plates=[dict(name='01-Gold',parts=[stl('Shell',shell,1),stl('Gold lid',lid,1)]),
            testplate.panels(),dict(name='03-Black',parts=[stl(n,x,4) for n,k,x in black]),
            dict(name='04-Halo',parts=[stl('Halo',b.diffuser(),3)])]
    gauges=[stl('ESP gauge',e.esp_gauge(shell),1),stl('Display gauge',l.lid(True)[0][2],1),
            stl('Compact port',p.usb_gauge(),1)]
    keys=[q for q in plates[2]['parts'] if q[0].startswith(('ESP','Display'))]
    checks=[*testplate.samples(),dict(name='00-Boards',parts=gauges),dict(name='00-Keys',parts=keys)]
    Path('gauges.json').write_text(json.dumps(dict(combined='Start-here-v7.6',plates=checks),indent=2))
    Path('manifest.json').write_text(json.dumps(dict(combined='Mini-DGX-Spark-v7.6-P2S',plates=plates),indent=2))
if __name__=='__main__':build()
