import os
import json
from itertools import combinations
import zipfile
import xml.etree.ElementTree as ET
import numpy as np
import trimesh
import manifold3d as m3d

# Spark v7.5 / millimetres. Nominal electronics envelopes, not a physical fit test.
# Outer chassis dimensions (mm) — assembled coords:
#   X = width (-W/2 .. +W/2)
#   Y = depth (-D/2 = front grille .. +D/2 = rear USB-C wall)
#   Z = height (0 = bottom .. H = top of chassis)
W = 85.0
D = 78.2
H = 28.6
WALL = 3.0
FLOOR_T = 2.8
R = 1.2
CLEAR = 0.28       # Tuned for Bambu Lab P2S CoreXY dimensional accuracy

# Electronics dimensions (mm)
# Inland 2.13" E-Ink Display (KS0461)
PCB_W = 76.4       # Keyestudio KS0461 listing
PCB_H = 34.5
GLASS_DX = -2.6    # glass centre, seen from the top; active area is PCB-centred
HEADER_X = 31.0    # right-angle 8-pin header solder row

# Inland ESP32-WROOM USB-C
ESP_W = 26.8       # channel; board is 25.4-26.0
ESP_L = 54.7       # channel; board is 53.5-54.0
SILL=.80
SHIFT=.55
STANDOFF_H = 15.2+SILL
FRONT=-37.40
BACK=37.55
F_LIP=-42.50
B_LIP=40.20
HALF=40.38
WIN_Y = -2.75  # separate display switch bank from raised ESP shield
WIN_X = 0.

# Rear USB-C cutout sized for standard USB-C cable boots (~12 x 6.5 mm)
USBC_W = 13.0
USBC_H = 7.5
USBC_Z = 21.25+SILL

# Removable Top Cover Lid dimensions
LID_TOP_T = 1.8

# 4-Color AMS Palette (easily reassigned to any AMS slot in Bambu Studio)
COLORS=dict(charcoal=('Black','#272624FF'),gold=('Basic Gray','#919395FF'),sand=('Silk+ Gold','#F4A925FF'),lime=('Matte Ivory White','#F3EFDEFF'))
PALETTE=os.environ.get('SPARK_PALETTE','Office').title()
assert PALETTE in ('Office','Original')
if PALETTE=='Original':
    COLORS=dict(charcoal=('Carbon','#272624FF'),gold=('Smoked titanium','#928772FF'),sand=('Pale satin champagne','#C9BCA1FF'),lime=('Translucent natural','#EEEEDFFF'))
LID_NAME='Gold lid' if PALETTE=='Office' else 'Champagne lid'

CS=m3d.CrossSection
def rounded_rect_pts(sx, sy, r, segments=32):
    r = min(r, sx / 2.0 - 0.01, sy / 2.0 - 0.01)
    if r <= 0.05:
        hx, hy = sx / 2.0, sy / 2.0
        return [[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy]]
    pts = []
    hx, hy = sx / 2.0 - r, sy / 2.0 - r
    corners = [
        (hx, hy, 0.0, np.pi / 2.0),
        (-hx, hy, np.pi / 2.0, np.pi),
        (-hx, -hy, np.pi, 3.0 * np.pi / 2.0),
        (hx, -hy, 3.0 * np.pi / 2.0, 2.0 * np.pi),
    ]
    n = max(6, segments // 4)
    for cx, cy, a0, a1 in corners:
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            pts.append([cx + r * np.cos(a), cy + r * np.sin(a)])
    return pts


def rounded_box(sx, sy, sz, r, segments=32):
    """Extruded rounded box centered in X,Y, spanning Z in [0, sz]."""
    cs = m3d.CrossSection([rounded_rect_pts(sx, sy, r, segments)])
    return m3d.Manifold.extrude(cs, sz)


def rounded_slot_y(sx, sz, depth_y, r):
    """Rounded slot along Y axis (centered in X, Z, spanning Y in [0, depth_y])."""
    box = rounded_box(sx, sz, depth_y, r)
    # Rotate +90 deg around X so Z -> -Y, then translate
    return box.rotate([-90, 0, 0])


def manifold_to_trimesh(man):
    mesh = man.to_mesh()
    verts = np.array(mesh.vert_properties, dtype=np.float64)[:, :3]
    faces = np.array(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    return tm


def extrude_yz(points, x, width):
    return m3d.Manifold.extrude(m3d.CrossSection([points]),width).rotate([90,0,90]).translate([x-width/2,0,0])

def box(x0,x1,y0,y1,z0,z1):
    return m3d.Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
def corner_sites():
    return [(a,b,a*36.2,yw-b*3.3,yw) for a in (-1,1) for b,yw in ((-1,-32.1),(1,36.1))]
def corbel(a,b,yw):
    sq=CS([[[0,0],[6.5,0],[6.5,6.5],[0,6.5]]])
    prism=sq.extrude(3)
    taper=sq.extrude(7,scale_top=(.02,.02)).mirror([0,0,1])
    return (prism+taper).scale([-a,-b,1]).translate([a*39.5,yw,22.6])
def magnet_cut(d=4.25):
    r=d/2
    return m3d.Manifold.cylinder(2.3,r,quality=64)+m3d.Manifold.cylinder(.4,r,r+.4,quality=64).translate([0,0,1.9])
def magnets(glue=0):
    assert 0<=glue<=.15
    return [pin(2,2).translate([x,y,z]) for _,_,x,y,_ in corner_sites()
            for z in (23.4+glue,26.-glue)]
pegs=[(-13.,-14.),(16.,8.)]
def foot():
    f=rounded_box(48,48,4.6,4).translate([0,-1.2,0])
    for x,y in pegs:f+=pin(1.5,1.2).translate([x,y,4.6])
    for x in (-17,17):
        for y in (-18.2,15.8):f-=pin(4.25,1).translate([x,y,-.5])
    for angle in range(0,360,90):
        for x in (-11,11):
            bump=extrude_yz([(23.8,1.4),(24.85,2.45),(24.85,4.6),(23.8,4.6)],x,4)
            f+=bump.rotate([0,0,angle]).translate([0,-1.2,0])
    return f

points=[(x,-29.6) for x in (-27.2,0,27.2)]+[(s*35.4,y) for s in (-1,1) for y in (-10,12)]+[(-27,32),(-7,32),(30.7,29.4)]
def downlights():
    return [pin(1.5,5.4).translate([x,y,-1.4])+pin(1.9,1).translate([x,y,4]) for x,y in points]
def vent_paths():
    vents=[]
    for x in (7,17,27):
        # Keep the simulated contact bars intact.
        for h in ((-4.7,) if x==17 else (-5.25,-2.95)):
            vents.append(rounded_box(5.6,1.0,8,.38).translate([x,h,-3.5]))
    return m3d.Manifold.batch_boolean(vents,m3d.OpType.Add)
def pin(r,h):return m3d.Manifold.cylinder(h,r,quality=40)
def diffuser():
    def ring(w,d,t,r,h):
        return rounded_box(w,d,h,r)-rounded_box(w-2*t,d-2*t,h+2,r-t).translate([0,0,-1])
    return ((rounded_box(82,82,.6,12)-rounded_box(50,50,2,4))+ring(82,82,1,12,3)+ring(52,52,1,5,3)).translate([0,-1.2,0])
columns=[-16,-8,0,8,16]
rows=[19.5,12]
def carrier():
    # local y becomes height; print with the lead side down.
    panel=rounded_box(43,18,2,1.2)
    for x in columns:
        for h in rows:panel-=pin(1.78,4).translate([x,h-15,-1])
    return [('LED rail','charcoal',panel)]
def esp_parts(width=25.4,length=53.6):
    # Measured nominal envelope; do not sum the overhangs into the actual PCB.
    front,rear=9.05-length/2,9.05+length/2
    parts=[box(12-width/2,12+width/2,front,rear,18,19.6),
           box(7.5,16.5,rear-5.9,rear+1.5,19.6,22.9),
           box(3,21,front-.9,front+24.7,19.6,23.2),
           box(3,21,front+24.7,rear-5.9,19.6,22.2)]
    for s in (-1,1):
        x=12+s*11.43
        # Stock 2.54 high header; final two pins get side-exit soldered
        # leads, not deep rigid housings. Pin tails are 0.64 square.
        last=rear-3.8
        parts+=[box(x-1,x+1,-15,33.4,19.6,20.8),
                box(x-1.27,x+1.27,-15.2,last+1.3,15.46,18),
                box(x-1.27,x+1.27,-15.2,last-5.08+1.4,3.5,15.46)]
        for y in [last,last-2.54]:
            parts.append(box(x-.32,x+.32,y-.32,y+.32,9.5,15.46))
    return [p.translate([0,-SHIFT,SILL]) for p in parts]
def side_part(m,s):
    return m.scale([s,1,1]).translate([12,0,0])
def guide(y0,y1):
    # Vertical side guide with a 45-degree lead-in; nothing overhangs the board.
    a=ESP_W/2
    prof=CS([[[a,2.8],[a+2,2.8],[a+2,21.8],[a+1.6,21.8],[a,20.2]]])
    return prof.extrude(y1-y0).rotate([90,0,0]).translate([0,y1,0])
def snap(s):return side_part(guide(27,36.1),s)
FRONT_STOP=9.05-ESP_L/2-.3
def pocket(s):
    f=FRONT_STOP-SHIFT
    p=guide(f-2,f+6)
    p+=extrude_yz([(f-2,2.8),(f,2.8),(f,20.2),(f-1.6,21.8),(f-2,21.8)],12.9,5)
    p+=extrude_yz([(f-4.6,2.8),(f-2,2.8),(f-2,17)],12.9,5)
    return side_part(p,s)
def build_chassis(arms=True):
    outer=rounded_box(W,D,H,R)
    # Gold edge posts continue forward across each panel face. No snap arms.
    for a,b in [(-43.7,-38.4),(38.4,41.3)]:
        outer+=rounded_box(85,b-a,H,.55).translate([0,(a+b)/2,0])
    shell=outer-rounded_box(79,68.2,32,1.4).translate([0,2,FLOOR_T])
    for x in (3,21):
        shell+=box(x-2,x+2,36.1-SHIFT,36.2,2.8,22)
    shell-=vent_paths().rotate([90,0,180]).translate([0,BACK,H/2+SILL])
    shell-=box(5.5,18.5,34,42,17.5+SILL,30)
    for a,b,cx,cy,yw in corner_sites():
        shell+=corbel(a,b,yw)
        shell-=magnet_cut().translate([cx,cy,23.4])
    # v7.6 underside uses keyed entry slots instead of peg bores.
    for x in (-27,-21,-15,-9,-3,27):
        shell-=rounded_box(2.3,6.2,8,.8).rotate([-90,0,0]).translate([x,34,22+SILL])
    for side in (-1,1):
        shell+=pocket(side)
        if arms:shell+=snap(side)
        # Continuous sculpted ESP32 support rail (replaces 3 separate pillars per side)
        # with a clean center wire-pass arch under the board.
        rail=rounded_box(2.8,51.0,STANDOFF_H,.8).translate([12+side*7,7.0,FLOOR_T])
        rail-=rounded_box(5.0,16.0,6.5,2.2).translate([12+side*7,7.0,FLOOR_T-0.5])
        shell+=rail
    for x,y in points:
        shell+=pin(2.34,1.2).translate([x,y,2.8])
        shell-=pin(1.78,6).translate([x,y,-1])
    # Rear power lamp sleeve, flat flange seat, integral 45-degree gusset.
    sleeve=extrude_yz([(31.8,12.6),(36.2,8.2),(36.2,17.9),(31.8,17.9)],33,5.8)
    assert abs((sleeve^corbel(1,1,36.1)).volume())<1e-6
    shell+=sleeve
    shell+=extrude_yz([(-32.2,18.5),(-31.6,19.1),(-31.6,25),(-32.2,25)],-27.2,5)
    for x,y,z in [(-26.6,-40,USBC_Z),(33,31,15)]:
        shell-=pin(1.85,12).rotate([-90,0,0]).translate([x,y,z])
    for x in columns:
        shell-=rounded_box(5.0,16,12,1.6).rotate([90,0,0]).translate([x,-31,15+SILL])
    def seat(x,y,w,d,h,z=2.8):
        return rounded_box(w,d,h,.4).translate([x,y,z])
    # Unified low-profile driver board tray (20 x 25 mm) with clean perimeter bezel & wire notches.
    tray_outer=rounded_box(23.0,28.0,5.4,1.6).translate([-16,11,FLOOR_T])
    tray_outer-=rounded_box(20.6,25.6,4.0,0.8).translate([-16,11,FLOOR_T+2.0])
    tray_outer-=rounded_box(16.0,21.0,6.0,1.2).translate([-16,11,FLOOR_T-0.2])
    # Wire exit cutouts on front, rear, and right sides of the tray bezel
    tray_outer-=rounded_box(10.0,32.0,4.2,0.8).translate([-16,11,FLOOR_T+2.0])
    tray_outer-=rounded_box(26.0,12.0,4.2,0.8).translate([-16,11,FLOOR_T+2.0])
    shell+=tray_outer
    for a in (-1,1):
        # Smooth fused L-cradle for front Jewel holder (lower profile than tall spikes).
        shell+=seat(a*25.3,-26.25,1.4,2.6,7.5)
        shell+=seat(a*23.55,-25.2,4.9,1.4,7.5)
        shell+=seat(a*11,-29.2,6,4,.3)
    # Clean sculpted low wire-channel guide rib along left bay (replaces 12 tiny pins).
    shell+=rounded_box(1.4,34.0,3.2,.6).translate([-31.3,1.0,FLOOR_T])
    # Slotted capacitor socket with unified inner ring seat.
    sock=pin(6.5,5.5)-pin(5.3,6.5)-rounded_box(4.6,9,6.5,.3).translate([0,5,0])
    sock+=(pin(5.5,2.0)-pin(3.4,2.5)).translate([0,0,0])
    shell+=sock.translate([-16,-13,FLOOR_T])
    # 1.5 mm overlap on both edges. Full-width sill and tapered lead-in.
    for lo,hi in [(F_LIP,FRONT),(BACK,B_LIP)]:
        shell-=box(-HALF,HALF,lo,hi,SILL,31)
        shell-=m3d.Manifold.hull(box(-HALF,HALF,lo,hi,H-1,H-.95)+box(-40.85,40.85,lo-.32,hi+.32,H,H+.2))
    shell-=box(-38.5,38.5,-45,F_LIP+.1,SILL,31)
    shell-=box(-38.5,38.5,B_LIP-.1,42,SILL,31)
    return [('shell','sand',shell)]

from scipy.spatial import Voronoi
def foam(face,mask,back,depth,seed):
    rng=np.random.default_rng(seed)
    pts=np.array([[1.65*(i+.5*(j%2)),1.46*j] for i in range(-38,39) for j in range(-16,17)])
    v=Voronoi(pts+rng.uniform(-.56,.56,pts.shape))
    cuts=[]
    for ids in v.regions:
        if not ids or -1 in ids: continue
        p=v.vertices[ids]
        if abs(p).max()>65: continue
        if np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))<0: p=p[::-1]
        poly=CS([p]).offset(-.27,m3d.JoinType.Miter) ^ mask
        for outline in poly.to_polygons():
            center=outline.mean(axis=0)
            cell=CS([outline-center])
            if cell.area()<.36: continue
            d=rng.uniform(.36,.68)
            bore=cell.scale([.74,.74]).extrude(depth-d+.14).translate([0,0,-.08])
            bevel=cell.scale([.74,.74]).extrude(d*1.05,scale_top=(1.36,1.36)).translate([0,0,depth-d])
            cuts.append((bore+bevel).translate([*center,back]))
    print('pore count',len(cuts),flush=True)
    return m3d.Manifold.batch_boolean([face]+cuts,m3d.OpType.Subtract)
def build_front_grille():
    base=rounded_box(80,28.6,.6,.9)
    face=rounded_box(80,28.6,4,.9).translate([0,0,.6])
    mask=CS([rounded_rect_pts(79,27.6,.7)])
    pads=[]
    for sign in (-1,1):
        x=sign*30.6
        mask-=CS([rounded_rect_pts(17.8,25,3.8)]).translate([x,0])
        face-=rounded_box(17,24,6,3.5).translate([x,0,0])
        pad=rounded_box(16.4,23.4,3.8,3.2).translate([x,0,.6])
        # Rounded capsule recess scooped along the long axis
        bowl=m3d.Manifold.cylinder(14,3.65,quality=48).rotate([90,0,0]).translate([0,7,0])
        for y in [-7,7]: bowl+=m3d.Manifold.sphere(3.65,40).translate([0,y,0])
        pads.append(pad-bowl.translate([34.2*sign,0,5.25]))
    lattice=foam(face,mask,.6,4,914)
    from badge import paths
    shape,word=paths()
    ink=word.extrude(.6).translate([0,0,3.8])
    lens=rounded_box(4.5,6.3,4.2,.35).translate([-26.6,6.95,0])
    mark=rounded_box(4.5,6.3,.4,.35).translate([-26.6,6.95,3.8])
    aperture=shape.extrude(.3).translate([0,0,4.2])
    base-=lens
    veil=rounded_box(40,16,.6,1).translate([0,.7,0])
    base-=veil
    grips=(pads[0]-lens-aperture-ink)+pads[1]
    return [('Diffuser','lime',veil),('shadow','charcoal',base),('foam','gold',lattice),('grips','sand',grips),('signal','lime',mark),('type','gold',ink)]
# Face down. Glass height above PCB minus compressed adhesive thickness.
FACE=.6
GLASS=(59.2,29.2)
def lid(sample=False):
    x,y=-WIN_X,0 if sample else WIN_Y
    panel=rounded_box(80,44,LID_TOP_T,2).translate([x,y,0]) if sample else rounded_box(W,85,LID_TOP_T,1.2).translate([0,-1.2,0])
    # Printed face down, so x is mirrored relative to the view from above.
    panel-=rounded_box(49,24.2,5,.75).translate([x,y,-1])
    panel-=rounded_box(60,30,5,.5).translate([x-GLASS_DX,y,FACE])
    # Ribbon bend (left, seen from above) and header solder tails (right).
    panel-=box(x+30,x+38.9,y-8.5,y+10.5,FACE,5)
    panel-=box(x-HEADER_X-2,x-HEADER_X+2,y-11.5,y+11.5,FACE,5)
    if not sample:
        for _,_,cx,cy,_ in corner_sites():
            panel+=rounded_box(6,6,2.8,1.2).translate([-cx,cy,LID_TOP_T])
            panel-=magnet_cut().translate([-cx,cy,2.4])
        # Post stops 0.3 above the USB-C can and keeps the board seated.
        panel+=m3d.Manifold.hull(rounded_box(9,5,.1,.8).translate([-12,31.6-SHIFT,LID_TOP_T-.1])+rounded_box(6,3.4,5.4-SILL,.8).translate([-12,31.6-SHIFT,LID_TOP_T]))
        # 0.4 lead-in along the underside of the notch, preserving a full 1 mm skin.
        for lo,hi in [(F_LIP,FRONT),(BACK,B_LIP)]:
            panel-=box(-40.95,40.95,lo-.55,hi+.55,.68,2.1)
        panel-=extrude_yz([(39.2,.92),(42,.92),(42,2),(38.6,2)],0,26)
    # Side ribs clear the two slide switches on the rear long edge.
    for cx,b in [(-26.5,1),(19,1),(-20,-1),(20,-1)]:
        panel+=rounded_box(12,1.6,3.6,.35).translate([x+cx,y+b*(PCB_H/2+.45+.8),FACE])
    return [('Fit gauge' if sample else LID_NAME,'sand',panel)]

def export_multicolor_3mf(assemblies_on_plate, out_path):
    """
    Writes a standards-compliant multi-part, multi-color .3mf file ready for Bambu Studio.
    Each assembly is a grouped <object> made of color-assigned sub-mesh <components>
    positioned on the 256 x 256 mm Bambu Lab P2S build plate (centered around X=128, Y=128).
    """
    NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    ET.register_namespace("", NS)

    model = ET.Element(f"{{{NS}}}model", {
        "unit": "millimeter",
        "xml:lang": "en-US",
    })
    ET.SubElement(model, f"{{{NS}}}metadata", {"name": "Title"}).text = f"Mini DGX Spark v7.6-{PALETTE} — Multicolor (Bambu Lab P2S)"
    ET.SubElement(model, f"{{{NS}}}metadata", {"name": "Application"}).text = "Mini DGX CAD"
    cfg = ET.Element("config")

    resources = ET.SubElement(model, f"{{{NS}}}resources")

    # Define 4 base materials (colors)
    color_keys = list(COLORS.keys())
    color_idx = {k: i for i, k in enumerate(color_keys)}
    basemats = ET.SubElement(resources, f"{{{NS}}}basematerials", {"id": "1"})
    for k in color_keys:
        cname, chex = COLORS[k]
        ET.SubElement(basemats, f"{{{NS}}}base", {
            "name": cname,
            "displaycolor": chex,
        })

    build = ET.SubElement(model, f"{{{NS}}}build")
    next_id = 2

    for asm_name, offset_xy, parts in assemblies_on_plate:
        comp_ids = []
        for part_name, color_key, tm in parts:
            obj_id = str(next_id)
            next_id += 1
            obj = ET.SubElement(resources, f"{{{NS}}}object", {
                "id": obj_id,
                "name": part_name,
                "type": "model",
                "pid": "1",
                "pindex": str(color_idx[color_key]),
            })
            mesh_el = ET.SubElement(obj, f"{{{NS}}}mesh")
            verts_el = ET.SubElement(mesh_el, f"{{{NS}}}vertices")
            for v in tm.vertices:
                ET.SubElement(verts_el, f"{{{NS}}}vertex", {
                    "x": f"{v[0]:.4f}",
                    "y": f"{v[1]:.4f}",
                    "z": f"{v[2]:.4f}",
                })
            tris_el = ET.SubElement(mesh_el, f"{{{NS}}}triangles")
            pidx = str(color_idx[color_key])
            for f in tm.faces:
                ET.SubElement(tris_el, f"{{{NS}}}triangle", {
                    "v1": str(int(f[0])),
                    "v2": str(int(f[1])),
                    "v3": str(int(f[2])),
                    "pid": "1",
                    "p1": pidx,
                })
            comp_ids.append(obj_id)

        # Group sub-parts into one assembly object so Bambu Studio keeps colors aligned!
        asm_id = str(next_id)
        entry = ET.SubElement(cfg,"object",id=asm_id)
        ET.SubElement(entry,"metadata",key="name",value=asm_name)
        ET.SubElement(entry,"metadata",key="extruder",value="1")
        for cid,(label,ck,_) in zip(comp_ids,parts):
            p=ET.SubElement(entry,"part",id=cid,subtype="normal_part")
            ET.SubElement(p,"metadata",key="name",value=label)
            ET.SubElement(p,"metadata",key="extruder",value=str(1+color_idx[ck]))
        next_id += 1
        asm_obj = ET.SubElement(resources, f"{{{NS}}}object", {
            "id": asm_id,
            "name": asm_name,
            "type": "model",
        })
        comps_el = ET.SubElement(asm_obj, f"{{{NS}}}components")
        for cid in comp_ids:
            ET.SubElement(comps_el, f"{{{NS}}}component", {"objectid": cid})

        ox, oy = offset_xy
        # 3MF affine transform matrix (3x4 row-major: m00 m01 m02 m10 m11 m12 m20 m21 m22 tx ty tz)
        transform = f"1 0 0 0 1 0 0 0 1 {ox:.3f} {oy:.3f} 0"
        ET.SubElement(build, f"{{{NS}}}item", {
            "objectid": asm_id,
            "transform": transform,
        })

    model_xml = ET.tostring(model, encoding="utf-8", xml_declaration=True)

    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="config" ContentType="application/octet-stream"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '</Types>'
    ).encode("utf-8")

    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        '</Relationships>'
    ).encode("utf-8")

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr("Metadata/model_settings.config",ET.tostring(cfg,encoding="utf-8",xml_declaration=True))
        zf.writestr("Metadata/project_settings.config",json.dumps({
            "filament_colour":[c[1][:7] for c in COLORS.values()],
            "filament_type":["PLA"]*4,"filament_diameter":["1.75"]*4,
            "filament_settings_id":["Generic PLA"]*4,
            "enable_support":"0","curr_bed_type":"Textured PEI Plate"
        },indent=2))


def rear():
    def box(w,h,r,x=0,y=0,z=-1,d=6):
        return rounded_box(w,h,d,r).translate([x,y,z])
    base=box(80,28.6,.9,z=0,d=.8)
    face=box(80,28.6,.9,z=.8,d=1.4)
    strip=box(74,13.6,2.5,0,-4.1)
    opening=box(13.0,7.5,2.2,-12,6.95)
    face-=opening
    base-=opening
    face-=strip
    plate=(strip^box(76,28,1,z=.8,d=1.2))-opening
    mask=CS([rounded_rect_pts(79,27.6,.7)])-CS([rounded_rect_pts(75,14.6,3)]).translate([0,-4.1])
    for x in (-27,3,9,15,21,27):base-=box(2.6,6.5,.8,x,7.7)
    mask-=CS([rounded_rect_pts(14.4,8.9,2.7)]).translate([-12,6.95])
    lattice=foam(face,mask,.8,1.4,47)
    for x in (-27,-23,-16,-12,-8,0):
        plate-=box(2.5,6.4,1.2,x,-4.1)
        plate+=box(.7,4,.3,x,-4.1,.8,.7)
    plate-=CS([[[-4,2],[-4,-.8],[-2.7,-2],[2.7,-2],[4,-.8],[4,2]]]).extrude(4).translate([7,-4.1,0])
    plate+=box(5.8,.65,.2,7,-4.1,.8,.7)
    plate-=box(8.3,5.3,.4,17,-4.7)+box(4.7,1.7,.2,17,-1.8)
    for j in range(6):plate+=box(.45,1.4,.1,14.5+j,-6,.8,.6)
    for x in (27,):
        plate-=box(8.3,6,.55,x,-4.1)
        plate+=box(6.4,.85,.25,x,-4.1,.8,.7)
    plate-=box(3.4,6,1.6,-33,-5)
    button=box(2.6,5.3,1.25,-33,-5,.8,1.2)
    dot=pin(.9,.4).translate([-33,-.1,1.6])
    bore=pin(.9,2).translate([-33,-.1,0])
    base-=bore
    base-=vent_paths()
    plate-=bore
    return [('Power lens','lime',dot),('Backing','charcoal',base),('Cellular grille','gold',lattice),('Port trim','sand',plate),('Button','charcoal',button)]
from pathlib import Path
out=Path('Spark-v7.6-'+PALETTE)
def screen_parts(x=0,y=WIN_Y,top=H+LID_TOP_T):
    def b(x0,x1,y0,y1,z0,z1):return box(x+x0,x+x1,y+y0,y+y1,top-z1,top-z0)
    hx,hy=PCB_W/2,PCB_H/2
    return [b(GLASS_DX-29.6,GLASS_DX+29.6,-14.6,14.6,.6,1.7),
            b(-hx,hx,-hy,hy,1.95,3.55),
            b(-hx-.4,-32.3,-7,9,.7,1.9),               # folded ribbon
            b(HEADER_X-1.2,HEADER_X+1.2,-10,10,.7,1.95),   # solder tails
            b(-33,23,-15.5,hy-1,3.55,5.6),               # components, FPC socket
            b(-4,19,hy-1,hy+.9,3.55,5.2),                # slide switches
            b(31.8,37,-10.6,10.6,3.55,19.5)]            # pins bent down + housings
def drop_check():
    shell=build_chassis()[0][2]
    for w,l in [(25.4,53.5),(26,54),(25.4,54.2)]:
        for dy in (FRONT_STOP+l/2-9.05+.03,36.1-l/2-9.05-.03):
            for dx in (-(ESP_W-w)/2+.02,0,(ESP_W-w)/2-.02):
                for h in np.linspace(14,0,57):
                    for p in esp_parts(w,l):
                        v=(p.translate([dx,dy,h])^shell).volume()
                        assert abs(v)<1e-6,(w,l,dx,dy,h,v,(p.translate([dx,dy,h])^shell).bounding_box())
    print('ESP32 straight drop-in clear: 25.4-26.0 x 53.5-54.2, full side play')
def main():
    drop_check()
    groups=[build_chassis(),lid(),lid(True),build_front_grille(),rear(),[('foot','charcoal',foot())],[('Halo','lime',diffuser())],carrier()]
    placed=[]
    def assemble(i,m):
        if i==2:return m.translate([300,0,0])
        if i==7:return m.rotate([90,0,0]).translate([0,-30.1,15])
        if i==0:return m
        if i in (1,2):return m.rotate([0,180,0]).translate([0,0,H+(LID_TOP_T if i==1 else 0)])
        if i==3:return m.rotate([90,0,0]).translate([0,FRONT-.25,H/2+SILL])
        if i==4:return m.rotate([90,0,180]).translate([0,BACK+.225,H/2+SILL])
        return m.translate([0,0,-4.6 if i==5 else -3])
    meshes=[]
    for i,g in enumerate(groups):
        for a,b in combinations(g,2): assert abs((a[2]^b[2]).volume())<1e-6,(a[0],b[0])
        gm=[]
        for n,k,m in g:
            tm=manifold_to_trimesh(m)
            assert tm.is_volume,n
            gm.append((n,k,tm))
            tm.export(n+'.stl')
            obj=assemble(i,m)
            for j,other in placed:
                if i!=j: assert abs((other^obj).volume())<1e-5,(i,j,n)
            placed.append((i,obj))
        meshes.append(gm)
    limits=np.array([obj.bounding_box() for i,obj in placed if i!=2])
    assert np.allclose(limits[:,:3].min(0),[-42.5,-43.7,-4.6],atol=1e-5,rtol=0)
    assert np.allclose(limits[:,3:].max(0),[42.5,41.3,30.4],atol=1e-5,rtol=0)
    hardware=magnets()
    for m in magnets(.15):
        assert all(abs((m^obj).volume())<1e-6 for i,obj in placed)
    for mock in screen_parts():
        hardware.append(mock)
        for i,obj in placed:assert abs((mock^obj).volume())<1e-6,('screen',i,mock.bounding_box(),(mock^obj).bounding_box())
    lamps=downlights()
    lamps+=[pin(1.5,5.4).rotate([90,0,0]).translate([-26.6,-31.6,USBC_Z]),pin(1.5,5.4).rotate([-90,0,0]).translate([33,31.8,15])]
    lamps += [pin(1.5,5.4).rotate([90,0,0]).translate([x,-30.1,h])+pin(1.9,1).rotate([-90,0,0]).translate([x,-30.1,h]) for x in columns for h in rows]
    hardware += [rounded_box(20,25,9,.5).translate([-16,11,4.8]),pin(5,16).translate([-16,-13,4.8])]
    for width,length in [(25.4,53.5),(26,54)]:
        for m in esp_parts(width,length):
            for i,obj in placed:assert abs((m^obj).volume())<1e-6,('esp',i,(m^obj).bounding_box())
    hardware+=esp_parts()
    lamps.append(pin(1.9,1).rotate([-90,0,0]).translate([33,30.8,15]))
    for a,b in combinations(hardware+lamps,2):assert abs((a^b).volume())<1e-6,(a.bounding_box(),b.bounding_box())
    for lamp in lamps+hardware:
        for i,obj in placed:assert abs((lamp^obj).volume())<1e-6,i
    test=rounded_box(12.2,6.6,25,1.8).rotate([-90,0,0]).translate([12,36.1,USBC_Z])
    air=vent_paths().rotate([90,0,180]).translate([0,BACK+.225,H/2+SILL])
    assert all(abs((air^obj).volume())<1e-6 for i,obj in placed)
    assert all(abs((test^obj).volume())<1e-6 for i,obj in placed)
    print('Clear: hardware, magnets, fascia, USB, airways, 85 × 85 × 35 mm')
    for title,items in [('01-Shell',[(0,128,128)]),('02-'+LID_NAME.replace(' ','-'),[(1,128,128)]),('00-Display-fit',[(2,128,128)]),('03-Front-and-rear',[(3,128,94),(4,128,158)]),('04-Base',[(5,128,128)]),('05-Halo',[(6,128,128)]),('06-Grille-rail',[(7,128,128)])]:
        path=out/(title+'.3mf')
        export_multicolor_3mf([(meshes[i][0][0]+' assembly',(x,y),meshes[i]) for i,x,y in items],path)
        scene=trimesh.load(path)
        print(title,scene.bounds,flush=True)
        assert all(t.is_volume for t in scene.geometry.values())
if __name__=='__main__': raise SystemExit('Use build76.py')
