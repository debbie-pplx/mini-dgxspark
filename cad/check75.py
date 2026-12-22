from model import *
shell=build_chassis()[0][2]
top=lid()[0][2].rotate([0,180,0]).translate([0,0,30.4])
z=zipfile.ZipFile(Path(__file__).resolve().parents[1]/'prints/Mini-DGX-Spark-v7.5-Plates-1-and-2-P2S.3mf')
root=ET.fromstring(z.read('3D/3dmodel.model'))
for i,(lo,hi,t) in enumerate([(F_LIP,FRONT,4.6),(BACK,B_LIP,2.2)],1):
    components=list(root.iterfind('.//{*}components'))[i+1]
    path=next(v for k,v in components[0].attrib.items() if k.endswith('}path'))
    objects=ET.fromstring(z.read(path.lstrip('/')))
    points=[]
    for obj,comp in zip(objects.iterfind('.//{*}object'),components,strict=True):
        assert obj.get('id')==comp.get('objectid')
        tf=np.fromstring(comp.get('transform'),sep=' ').reshape(4,3)
        v=np.array([[float(a.get(k)) for k in 'xyz'] for a in obj.iterfind('.//{*}vertex')])
        points.extend(v@tf[:3]+tf[3])
    assert np.allclose(np.min(points,axis=0),[-40,-14.3,0],atol=.001)
    assert np.allclose(np.max(points,axis=0),[40,14.3,t],atol=.001)
    y=(lo+hi-t)/2
    swept=box(-40.25,40.25,y-.16,y+t+.16,SILL,61)
    for obstacle in [shell,*esp_parts(26,54),*magnets()]:
        assert abs((swept^obstacle).volume())<1e-6
    seated=box(-HALF,HALF,lo,hi,SILL,SILL+28.6)
    assert abs((seated^top).volume())<1e-6
    # Outer solid borders engage each lip, even displaced away by full play.
    for sign in (-1,1):
        edge=box(38.6,39.62,y,y+t,3,26).scale([sign,1,1])
        assert (edge.translate([0,(-1 if i==1 else 1)*.65,0])^shell).volume()>1
    for dz,obstacle in [(-.2,shell),(.5,top)]:
        assert (seated.translate([0,0,dz])^obstacle).volume()>1
    print(i,'actual Plate 2 extents',np.ptp(points,axis=0),'sweep clear, stops and outer lips present')
for n in ('shell','Gold lid'):
    a=trimesh.load(n+'.stl')
    assert a.is_volume and a.body_count==1,(n,a.body_count)
    print(n,a.extents)
