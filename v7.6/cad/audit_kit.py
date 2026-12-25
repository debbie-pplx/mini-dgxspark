"""Compare a clean CAD build to three sliced projects, without re-slicing.

Usage: python audit_kit.py CLEAN_CAD_DIR FULL.3mf TESTS.3mf WIDE.3mf
Optional --reports FULL_RESULT.json TEST_RESULT.json WIDE_RESULT.json
uses Bambu Studio's original slice reports for extra filament checks.
"""
import argparse, json, hashlib, tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter
from zipfile import ZipFile
import numpy as np
from scipy.spatial import cKDTree
import trimesh
import package76 as pkg

def meshes(file):
    out={}
    with ZipFile(file) as z:
        model=ET.fromstring(z.read(pkg.MODEL))
        cfg=ET.fromstring(z.read(pkg.CONFIG))
        for obj in cfg.findall('object'):
            name=pkg.meta(obj,'name')
            group=model.find(".//{*}object[@id='%s']/{*}components"%obj.get('id'))
            for part in obj.findall('part'):
                pid=part.get('id')
                comp=group.find("{*}component[@objectid='%s']"%pid)
                path=next((v.lstrip('/') for k,v in comp.attrib.items() if k.endswith('}path')),None)
                src=ET.fromstring(z.read(path)) if path else model
                node=src.find(".//{*}object[@id='%s']/{*}mesh"%pid)
                pts=np.array([[float(v.get(k)) for k in 'xyz'] for v in node.find('{*}vertices')])
                if comp.get('transform'):
                    tr=np.fromstring(comp.get('transform'),sep=' ').reshape(4,3)
                    pts=pts@tr[:3]+tr[3]
                key=(name,pkg.meta(part,'name'))
                assert key not in out
                out[key]=(pts,len(node.find('{*}triangles')))
    return out

def compare(base,file,specs,report):
    expected={}
    with tempfile.TemporaryDirectory() as tmp:
        for p in specs:
            p['quality']={**pkg.QUALITY,**p.get('process',{})}
            if 'raw' in p:
                raw=base/p['raw']
                p['expected']=pkg.remap_raw(raw,Path(tmp)/'raw.3mf',[4,2,1,3])
                expected.update(meshes(raw))
            else:
                p['expected']=[]
                for name,slot in p['parts']:
                    mesh=trimesh.load(base/name)
                    assert mesh.is_volume and mesh.body_count==1
                    expected[name,name]=(mesh.vertices,len(mesh.faces))
                    p['expected'].append((name,((name,slot),)))
    with ZipFile(file) as z:
        assert z.testzip() is None
        cfg=ET.fromstring(z.read(pkg.CONFIG))
        settings=json.loads(z.read(pkg.SETTINGS))
        assert settings['printer_model']=='Bambu Lab P2S' and settings['nozzle_diameter']==['0.4']
        assert settings['filament_settings_id']==[n for n,_ in pkg.AMS]
        assert settings['filament_colour']==[c for _,c in pkg.AMS]
        assert settings['curr_bed_type']==pkg.BED and float(settings['layer_height'])==.12
        assert len(cfg.findall('plate'))==len(specs)
        objs={o.get('id'):pkg.assignments(o) for o in cfg.findall('object')}
        for i,p in enumerate(specs,1):
            key='Metadata/plate_%d.gcode'%i
            assert hashlib.md5(z.read(key)).hexdigest()==z.read(key+'.md5').decode().strip().lower()
            plate=next(n for n in cfg.findall('plate') if pkg.meta(n,'plater_id')==str(i))
            assert pkg.meta(plate,'plater_name')==p['name']
            assert Counter(objs[pkg.meta(t,'object_id')] for t in plate.findall('model_instance'))==Counter(p['expected'])
    if report:
        rows=pkg.check(file,json.loads(report.read_text()),specs)
        assert all(not r['warning'] and not r['support_used'] for r in rows)
    got=meshes(file)
    assert expected.keys()==got.keys()
    worst=0.
    for obj in set(k[0] for k in got):
        keys=[k for k in got if k[0]==obj]
        def center(data):
            v=np.vstack([data[k][0] for k in keys])
            return (v.max(0)+v.min(0))/2
        offset=center(expected)-center(got)
        for k in keys:
            a,n=expected[k]
            b,m=got[k]
            assert n==m,(k,n,m)
            b=b+offset
            err=max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max())
            assert err<.001,(k,err)
            worst=max(worst,err)
    print(file.name,len(got),'regions; max aligned vertex error %.7f mm'%worst)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path)
    parser.add_argument('files',nargs=3,type=Path)
    parser.add_argument('--reports',nargs=3,type=Path,default=[None]*3)
    args=parser.parse_args()
    for stem,file,report in zip(['manifest','gauges','panelcheck'],args.files,args.reports):
        specs=json.loads((args.base/(stem+'.json')).read_text())['plates']
        if stem=='panelcheck':specs=[p for p in specs if p['name']=='Alt-Wide']
        compare(args.base,file,specs,report)
