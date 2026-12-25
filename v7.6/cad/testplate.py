import model as m, panels as p, locks76 as l
import json
from pathlib import Path

def save(name,groups):
    batch=[]
    for title,x,y,g in groups:
        meshes=[]
        for n,k,s in g:
            t=m.manifold_to_trimesh(s)
            assert t.is_volume,n
            meshes.append((n,k,t))
        batch.append((title,(x,y),meshes))
    m.export_multicolor_3mf(batch,Path(name+'.3mf'))
    return {'name':name,'raw':name+'.3mf'}

def panels():
    return save('02-Panels',[('Front',128,94,p.build_front_grille()),('Rear',128,158,p.rear())])

def samples():
    gray=(p._rect(36,20.78,.9)-m.CS([q for q in p._grille(True)[1] if abs(q[:,0]).max()<=17 and abs(q[:,1]).max()<=9.39])).extrude(4)
    tile=m.box(-3.2,3.2,-3.2,3.2,0,4.6)-l.pocket().translate([0,0,4.6])
    lid_tile=(m.rounded_box(6,6,4.60,1.2)-l.pocket(l.LID_GATE).rotate([0,0,-90]).translate([0,0,4.60]))
    return [save('00-Ports',[('Compact',100,105,[('Compact','sand',p.usb_gauge())]),
        ('Wide',150,105,[('Wide','sand',p.usb_gauge(True))]),
        ('Pocket A',99,133,[('Pocket A','sand',tile)]),
        ('Pocket B',114,133,[('Pocket B','sand',lid_tile)])]),
        save('00-Grille',[('Grille',128,128,[('Gray','gold',gray.translate([0,0,.6])+m.box(-18,18,-10.39,10.39,0,.6))])])]

if __name__=='__main__':
    Path('panelcheck.json').write_text(json.dumps({'plates':[panels(),*samples(),save('Alt-Wide',[('Wide rear',128,128,p.rear(True))])]}))
