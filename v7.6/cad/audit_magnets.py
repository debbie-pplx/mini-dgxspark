"""Inspect commanded pocket clearances in both combined 3MFs, not actual fit."""
import json
import sys
from zipfile import ZipFile
import numpy as np
import shapely as sh
from audit_gray import layers
from model import corner_sites
from locks76 import BODY_END, LID_END, ROOF, DEPTH

def inspect(path):
    with ZipFile(path) as z:
        info=json.loads(z.read('Metadata/plate_1.json'))
        slots=[]
        for obj in info['bbox_objects']:
            x,y=np.reshape(obj['bbox'],(2,2)).mean(0)
            name=obj['name']
            if name in ['Pocket A','Pocket B']:
                u,v=(0,1) if name=='Pocket A' else (1,0)
                slots.append((name,x,y,u,v,LID_END))
            if name in ['Shell.stl','Gold lid.stl']:
                for a,b,cx,cy,_ in corner_sites():
                    is_lid=name=='Gold lid.stl'
                    u,v=(a,0) if is_lid else (0,-b)
                    slots.append((name,x+cx,y+1.2+cy,u,v,LID_END if is_lid else BODY_END))
        assert len(slots) in (2,8)
        values=[[] for _ in slots]
        prev=0
        for h,g in layers(z.open('Metadata/plate_1.gcode'),info['first_extruder']):
            mid=(h+prev)/2
            prev=h
            for i,(_,x,y,u,v,top) in enumerate(slots):
                if not top-ROOF-DEPTH<mid<top:continue
                xy=g[:,:4].reshape(-1,2,2)
                keep=((xy.max(1)>[x-4,y-4]) & (xy.min(1)<[x+4,y+4])).all(1)
                lines=sh.linestrings(xy[keep])
                def free(d):
                    return (2*sh.distance(lines,sh.Point(x+d*u,y+d*v))-g[keep,4]).min()
                values[i].append((h,free(0),free(1.82)))
        for slot,rows in zip(slots,values):
            r=np.array(rows)
            hole=r[r[:,1]>1]
            cover=r[r[:,1]<=1]
            print(slot[0], 'cavity %.3f, throat %.3f..%.3f, open/cover layers %d/%d'%(
                  hole[:,1].min(),hole[:,2].min(),hole[:,2].max(),len(hole),len(cover)))
            assert len(hole)>=18 and len(cover)>=3 and cover[:,0].min()>hole[:,0].max()
            assert hole[:,1].min()>4.15 and 3.75<hole[:,2].min()<=hole[:,2].max()<4

if __name__=='__main__':
    for path in sys.argv[1:]:inspect(path)
