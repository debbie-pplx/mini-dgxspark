"""PYTHONPATH=../v7.6/cad python front78.py [sample|front] in a clean work dir."""
import sys,json
from pathlib import Path
import numpy as np, manifold3d as md
from scipy.ndimage import gaussian_filter
from model import rounded_box as rb
import testplate,badge
def field():
    y,x=np.mgrid[-15:15.01:.25,-41:41.01:.25]
    rng=np.random.default_rng(780)
    def noise(s):
        a=gaussian_filter(rng.normal(size=x.shape),s)
        return a/a.std()
    z=4.3+.30*np.tanh(.88*noise(1.26)+.42*noise(.68)+.21*noise(2.5))
    z+=np.clip((abs(x)-38.3)/.5,0,1)*(4.6-z)
    i=np.arange(x.size).reshape(x.shape)
    a=i[:-1,:-1].flatten()
    b=a+x.shape[1]
    rim=np.r_[i[0,:-1],i[:-1,-1],i[-1,:0:-1],i[:0:-1,0]]
    nxt=np.roll(rim,-1)
    j=x.size+np.arange(len(rim))
    k=np.roll(j,-1)
    f=np.vstack([np.c_[a,a+1,b],np.c_[a+1,b+1,b],np.c_[rim,j,nxt],np.c_[j,k,nxt],np.c_[k,j,0*j+j[-1]+1]])
    v=np.c_[x.flat,y.flat,z.flat]
    v=np.vstack([v,np.c_[v[rim,:2],0*rim],[0,0,0]])
    s=md.Manifold(md.Mesh(v.astype('f'),f.astype('uint32')))
    assert s.status()==md.Error.NoError
    return s
def front():
    gray=field()^rb(80,28.6,4.6,.9)
    bowl=md.Manifold.cylinder(14.6,2.87,quality=48).rotate([90,0,0]).translate([0,7.3,0])
    for y in [-7.3,7.3]:
        bowl+=md.Manifold.sphere(2.87,40).translate([0,y,0])
    pads=[]
    for sign in [-1,1]:
        gray-=rb(14,23.2,5,3.45).translate([sign*30.55,0,.6])
        pad=rb(13.4,22.6,3.8,3.15).translate([sign*30.55,0,.6])
        pads.append(pad-bowl.translate([sign*33.53,0,4.99]))
    shape,word=badge.paths()
    ink=word.extrude(.6).translate([0,0,3.8])
    lens=rb(4.5,6.3,4.2,.35).translate([-26.6,6.95,0])
    mark=rb(4.5,6.3,.4,.35).translate([-26.6,6.95,3.8])
    gray-=lens
    pads[0]=pads[0]-lens-shape.extrude(.3).translate([0,0,4.2])-ink
    assert len(gray.decompose())==1
    return [('Grain','gold',gray),('Grips','sand',pads[0]+pads[1]),('Signal','lime',mark),('Type','gold',ink)]
if __name__=='__main__':
    sample=sys.argv[1]=='sample'
    parts=[('Grain','gold',field()^rb(28,16,4.6,.9))] if sample else front()
    for i,(n,_,a) in enumerate(parts):
        print(n,a.bounding_box(),a.volume())
        for _,_,b in parts[:i]:assert abs((a^b).volume())<1e-5
    plate=testplate.save('Spark-v7.8-'+('Grain' if sample else 'Front'),[('Sample' if sample else 'Front',128,128,parts)])
    Path(sys.argv[1]+'.json').write_text(json.dumps({'plates':[plate]}))
