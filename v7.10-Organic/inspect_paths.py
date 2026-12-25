from refine import *
import zipfile,audit_gray
def measure(path):
    old='Plates-1-and-2' in str(path)
    sample='Sample' in str(path)
    a=original if old else list(layout())
    if sample:a=[q for q in a if sh.box(-12.35,-7.35,12.35,7.35).contains(q)]
    if not old:a=[sh.affinity.scale(q,.94,.94,origin='centroid') for q in a]
    with zipfile.ZipFile(path) as f:
        key='Metadata/plate_'+('2' if old else '1')
        info=json.loads(f.read(key+'.json'))
        o=next(q for q in info['bbox_objects'] if q['name']==('Diffuser assembly' if old else 'Sample' if sample else 'Front'))
        offset=np.array(o['bbox']).reshape(2,2).mean(0)
        centers=sh.get_coordinates(sh.get_point(sh.maximum_inscribed_circle(a,tolerance=.002),0))
        pts=sh.points(centers+offset)
        d=np.full(len(a),10.)
        steps=0
        for z,s in audit_gray.layers(f.open(key+'.gcode'),info['first_extruder']):
            if z<=.66:continue
            lines=sh.linestrings(s[:,:4].reshape(-1,2,2))
            i,j=sh.STRtree(lines).query(pts,predicate='dwithin',distance=1.55)
            assert len(set(i))==len(a),(z,len(set(i)),len(a))
            np.minimum.at(d,i,2*sh.distance(pts[i],lines[j])-s[j,4])
            steps+=1
    assert steps>=32
    for k in np.where(d<.4)[0]:print(k,centers[k],d[k])
    print(path,steps,len(d),'min/p10/median/max',np.percentile(d,[0,10,50,100]),'below 0.4',sum(d<.4),'closed',sum(d<=0),flush=True)
for f in sys.argv[1:]:measure(f)
