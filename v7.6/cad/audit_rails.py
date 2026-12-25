"""Verify shipped meshes in assembly coordinates. Run with full project path."""
import sys
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import numpy as np
import manifold3d as md
from model import box

def unpack(path):
    parts={}
    with ZipFile(path) as z:
        cfg=ET.fromstring(z.read('Metadata/model_settings.config'))
        root=ET.fromstring(z.read('3D/3dmodel.model'))
        for item in cfg.findall('object'):
            name=item.find("metadata[@key='name']").get('value')
            if name not in ['Shell.stl','Gold lid.stl','Front','Rear']:continue
            obj=root.find(".//{*}object[@id='%s']"%item.get('id'))
            children=[]
            for comp in obj.find('{*}components'):
                path=next(v for k,v in comp.attrib.items() if k.endswith('}path'))
                node=ET.fromstring(z.read(path.lstrip('/'))).find(
                    ".//{*}object[@id='%s']/{*}mesh"%comp.get('objectid'))
                v=np.array([[float(p.get(k)) for k in 'xyz'] for p in node.find('{*}vertices')])
                f=np.array([[int(p.get('v'+k)) for k in '123'] for p in node.find('{*}triangles')],np.uint32)
                mat=np.fromstring(comp.get('transform'),sep=' ').reshape(4,3)
                s=md.Manifold(md.Mesh(np.ascontiguousarray(v@mat[:3]+mat[3],np.float32),f))
                assert s.status()==md.Error.NoError and s.volume()>0,(name,s.status())
                children.append(s)
            limits=np.array([p.bounding_box() for p in children])
            a,b=limits[:,:3].min(0),limits[:,3:].max(0)
            print(name,len(children),'extents',np.round(b-a,4))
            center=(a+b)/2
            offset=[-center[0],-center[1]-(1.2 if name.endswith('stl') else 0),-a[2]]
            parts[name]=[p.translate(offset) for p in children]
    return parts

def check(path):
    parts=unpack(path)
    shell,=parts['Shell.stl']
    lid,=parts['Gold lid.stl']
    lid=lid.rotate([0,180,0]).translate([0,0,30.4])
    def vol(a,b):return abs((a^b).volume())
    for sx in (-1,1):
        for sy in (-1,1):
            assert vol(shell,lid.translate([sx*.15,sy*.15,0]))<.005
    for name,lo,hi,t in [('Front',-42.5,-37.4,4.6),('Rear',37.55,40.2,2.2)]:
        front=name=='Front'
        y=(lo+hi-t)/2
        dims=np.array([p.bounding_box() for p in parts[name]])
        assert np.allclose(dims[:,3:].max(0)-dims[:,:3].min(0),[80,28.6,t],atol=.0001)
        # +0.10 mm error per side of panel AND -0.10 per side of rail.
        sweep=box(-40.2,40.2,y-.2,y+t+.2,.801,62)
        assert vol(shell,sweep)<.001,name
        # Worst lateral travel, test both directions of escape on each end.
        seated=[p.rotate([90,0,0 if front else 180]).translate([0,y+t if front else y,15.1])
                for p in parts[name]]
        for dx in [-.379,.379]:
            for dy in [lo-y+.001,hi-y-t-.001]:
                at=[p.translate([dx,dy,.001]) for p in seated]
                assert sum(vol(p,shell)+vol(p,lid) for p in at)<.001
                for sign in (-1,1):
                    local=shell^box(38.51,41,-44,42,3,26).scale([sign,1,1])
                    for move in (-.7,.7):
                        assert sum(vol(p.translate([0,move,0]),local) for p in at)>1,(name,dx,dy,sign,move)
                for dz,stop in [(-.1,shell),(.45,lid)]:
                    assert sum(vol(p.translate([0,0,dz]),stop) for p in at)>1,(name,dz)
        # Gauge tangent limits from the exported mesh, not process capability.
        def gap(axis,obstacle):
            a,b=0.,.8
            for _ in range(14):
                mid=(a+b)/2
                if vol(box(-40,40,y,y+t,.801,29.4).translate(np.eye(3)[axis]*mid),obstacle)>.001:b=mid
                else:a=mid
            return round(a,3)
        print(name,'one-sided center travel XYZ mm',gap(0,shell),gap(1,shell),gap(2,lid),
              'four extreme positions and both lips retained')

if __name__=='__main__':check(sys.argv[1])
