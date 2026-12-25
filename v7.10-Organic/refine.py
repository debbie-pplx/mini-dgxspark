"""Original pore profiles at Z=2 mm, from the printed v7.3 Plate 2 mesh.
Run from this folder with the v7.6/cad folder on PYTHONPATH."""
import shapely as sh,numpy as np,json,sys
from pathlib import Path
import panels as p,testplate
from model import rounded_box as rb
import manifold3d as md
from shapely.geometry.polygon import orient
original=[sh.Polygon(a) for a in json.loads(Path('profiles.json').read_text())]
def layout():
    # Local budgets protect neighboring walls and both grip reveals.
    dist=sh.distance(np.array(original)[:,None],original)+10*np.eye(len(original))
    core=sh.length(sh.maximum_inscribed_circle(original,tolerance=.003))*2
    frame=sh.box(-40,-14.3,40,14.3)
    for x in [-30.6,30.6]:frame=frame.difference(sh.box(x-5,-8.5,x+5,8.5).buffer(3.5))
    edge=sh.distance(frame.boundary,original)
    budget=np.clip((.91-core)*.54+.065,.087,.28)
    for i,j in zip(*np.where(np.triu(dist<1.3,1))):
        extra=budget[i]+budget[j]+.57-dist[i,j]
        if extra>0:
            # Give the smaller pore first claim on the available space.
            a,b=(i,j) if core[i]<core[j] else (j,i)
            share=min(budget[b]-.035,extra*.58)
            budget[b]-=share
            budget[a]-=extra-share
    out=[]
    for poly,d,e in zip(original,budget,edge):
        d=min(d,max(.02,e-.48))
        smooth=poly.buffer(-.085,join_style=2).buffer(.085+d,quad_segs=3).simplify(.012)
        assert smooth.geom_type=='Polygon' and not smooth.is_empty
        out.append(smooth)
    for i,poly in enumerate(out):
        axis=sh.maximum_inscribed_circle(poly,tolerance=.003)
        if axis.length>=.34:continue
        pt=sh.get_point(axis,0)
        allowed=frame.buffer(-.45)
        r=min(.35,min(sh.distance(pt,out[:i]+out[i+1:]))-.545)
        if r>axis.length:
            b=poly.union(pt.buffer(r,quad_segs=5).intersection(allowed))
            if b.geom_type=='Polygon':out[i]=b.simplify(.004)
    # Two unusually narrow edge cells. Round the inward neck while
    # reserving a wall to the adjacent opening and to the grip recess.
    for x,y in [(-21.30,-5.72),(21.31,-9.06)]:
        pt=sh.Point(x,y)
        k=next(i for i,q in enumerate(out) if q.contains(pt))
        out[k]=out[k].union(pt.buffer(.34,quad_segs=6)).convex_hull
        guard=out[k].buffer(.545,quad_segs=5)
        for j,q in enumerate(out):
            if j!=k and q.intersects(guard):
                out[j]=q.difference(guard)
                assert out[j].geom_type=='Polygon' and out[j].area>.2
    yield from out
def build(sample):
    parts=p.build_front_grille()
    face=rb(80,28.6,4,.9).translate([0,0,.6])
    for sign in (-1,1):face-=rb(17,24,6,3.5).translate([30.6*sign,0,0])
    if sample:face=rb(26,16,4.6,.9)
    cuts=[]
    for poly in layout():
        if sample and not sh.box(-12.35,-7.35,12.35,7.35).contains(poly):continue
        c=np.array(poly.centroid.coords[0])
        a=np.array(orient(poly).exterior.coords[:-1])-c
        # A short flare: no thin projecting rim or overhang.
        cs=md.CrossSection([a])
        throat=cs.scale([.94,.94])
        cut=throat.extrude(3.78)+(throat.extrude(.25,scale_top=(1.064,1.064)).translate([0,0,3.76]))
        cuts.append(cut.translate([*c,.6]))
    face=md.Manifold.batch_boolean([face]+cuts,md.OpType.Subtract)
    print('pores',len(cuts),face.status(),flush=True)
    assert len(face.decompose())==1
    if sample:return [('Organic','gold',face)]
    parts[2]=('Organic','gold',face)
    return parts
if __name__=='__main__':
    sample=sys.argv[1]=='sample'
    parts=build(sample)
    for i,(_,_,a) in enumerate(parts):
        for _,_,b in parts[:i]:assert abs((a^b).volume())<1e-5
    plate=testplate.save('Spark-v7.10-'+('Sample' if sample else 'Front'),[('Sample' if sample else 'Front',128,128,parts)])
    Path(sys.argv[1]+'.json').write_text(json.dumps({'plates':[plate],'process':{'outer_wall_speed':['32']*3,'top_surface_speed':['30']*3}}))
