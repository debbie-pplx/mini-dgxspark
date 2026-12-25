from PIL import Image,ImageDraw,ImageFont
import numpy as np
import trimesh
from model import H,D,WIN_X,WIN_Y,LID_TOP_T
from pathlib import Path
import cv2
root=Path(__file__).parent
colors=dict(c=(67,74,86),g=(218,183,118),b=(53,132,250),p=(244,68,149),w=(246,246,232),s=(191,202,213))

def render(parts,az,el):
    w,h=2160,1376
    a,e=np.radians([az,el])
    eye=np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)])
    right=np.array([-np.sin(a),np.cos(a),0])
    basis=np.stack([right,np.cross(right,eye),eye],axis=1)
    vertices=np.vstack([m.vertices for m,k in parts])@basis
    scale=np.min([w,h]/np.ptp(vertices[:,:2],axis=0))*.93
    center=(vertices.max(0)+vertices.min(0))/2
    depth=np.full((h,w),-1e5,np.float32)
    pixels=np.full((h,w,3),[244,244,241],np.uint8)
    emit=np.zeros((h,w),np.uint8)
    light=eye*.72-right*.48+np.array([0,0,.53])
    light/=np.linalg.norm(light)
    for m,k in parts:
        verts=(m.vertices@basis-center)*scale+[w/2,h/2,0]
        norm=m.face_normals
        shade=.41+.62*np.maximum(0,norm@light)+.18*norm[:,2]+.34*np.maximum(0,norm@((light+eye)/np.linalg.norm(light+eye)))**16
        if k=='s':shade=np.minimum(shade,1.05)
        if k=='g': shade=.32+.8*np.maximum(0,norm@light)+.46*np.maximum(0,norm@((light+eye)/np.linalg.norm(light+eye)))**9
        for face,brightness in zip(m.faces,shade):
            t=verts[face]
            x0,y0,z0=t[0]
            (dx,dy,dz),(ex,ey,ez)=t[1:]-t[0]
            det=dx*ey-ex*dy
            if det>=-1e-8: continue
            l,u=np.ceil(t[:,:2].min(0)).astype(int)
            r,b=np.floor(t[:,:2].max(0)).astype(int)+1
            if r<=l or b<=u: continue
            y,x=np.ogrid[u:b,l:r]
            v=((x-x0)*ey-(y-y0)*ex)/det
            q=((y-y0)*dx-(x-x0)*dy)/det
            z=z0+v*dz+q*ez
            buf=depth[u:b,l:r]
            visible=(q>=-1e-7)&(v>=-1e-7)&(v+q<=1.0000001)&(z>buf)
            emit[u:b,l:r][visible]={'l':1,'a':2,'d':3}.get(k,0)
            buf[visible]=z[visible]
            pixels[u:b,l:r][visible]=np.clip(np.array(colors[k])*brightness,0,255)
    # Contact shading from the visible depth field, not painted polygon outlines.
    mask=depth>-1e4
    ao=np.zeros_like(depth)
    for d in [3,7,13,20,28]:
        layer=np.zeros_like(depth)
        for axis in [0,1]:
            for delta in [d,-d]:
                diff=np.roll(depth,delta,axis)-depth
                layer+=((diff>d*1.8)&(diff<scale*55))*.042
        ao+=cv2.GaussianBlur(layer,(0,0),d*.55)
    shadow=cv2.GaussianBlur(mask.astype('float32'),(0,0),22)
    f=np.where(mask,1-ao,1-.17*np.roll(shadow,14,axis=0))
    X,Y=np.meshgrid(np.linspace(-1,1,w),np.linspace(-1,1,h))
    rng=np.random.default_rng(10)
    f[mask]*=(.94+.17*np.exp(-((X+.38+Y*.58)/.36)**2)+.055*X-.07*Y+rng.normal(0,.022,(h,w)))[mask]
    rgb=pixels*f[:,:,None]
    for idx,tint,gain in [(1,[118,200,0],.08),(2,[248,196,123],.22)]:
        sel=emit==idx
        rgb[sel]=tint
        if sel.any():
            bloom=cv2.GaussianBlur(sel.astype('float32'),(0,0),12)
            rgb+=bloom[:,:,None]*np.array(tint)*gain
    if active:
        sel=emit==3
        if sel.any():
            ys=np.nonzero(sel)[0]
            curve=np.clip((ys.max()-np.arange(h))/(ys.max()-ys.min()),0,1)**1.45
            q=curve[:,None]*sel
            rgb[sel]=[52,43,30]
            rgb+=(q+.65*cv2.GaussianBlur(q,(0,0),6))[:,:,None]*[212,156,78]
    return Image.fromarray(np.clip(rgb,0,255).astype('uint8')).resize((w//2,h//2),Image.Resampling.LANCZOS)

import model as m, panels as p, lid76 as l, locks76 as k, base76 as b
import electronics76 as e, jewel76 as j, lamps76 as led
active=False
colors.update(gold=(224,173,77),gray=(144,148,151),ivory=(238,235,216),
              black=(53,57,61),board=(34,115,115),metal=(164,183,193))
def sheet():
    shell=led.modify_shell(b.modify_shell(e.modify_shell(k.rebuild(m.build_chassis()[0][2]))))
    lid=k.rebuild(l.lid()[0][2],True)
    base=[(shell,'gold'),(b.foot().translate([0,0,-4.6]),'black'),
          (b.diffuser().translate([0,0,-3]),'ivory')]
    exterior=base+[(lid.rotate([0,180,0]).translate([0,0,30.4]),'gold'),
                   (l.screen_parts()[0],'ivory')]
    # Depict the port mouth within the nominal jack envelope, for context
    # only. This illustration does not alter the port or print geometry.
    mouth=m.rounded_box(8.3,2.65,1,1.25).rotate([-90,0,0]).translate([12,36.01,22.05])
    exterior.extend([(m.esp_parts(26,54)[1],'metal'),(mouth,'black')])
    for i,group in enumerate([p.build_front_grille(),p.rear()]):
        for _,color,x in group:
            solid=x.rotate([90,0,i*180]).translate([0,37.775 if i else -37.65,15.1])
            exterior.append((solid,dict(charcoal='black',lime='ivory',sand='gold',gold='gray')[color]))
    inner=base+[(s,'black') for _,_,s in e.placed_extras()+j.installed_parts()]
    inner+=[(s,'board' if i==0 else 'metal' if i in (1,2) else 'black') for i,s in enumerate(m.esp_parts(26,54))]
    inner+=[(e.driver_mock(),'board'),(m.pin(5,16).translate([-16,-13,4.8]),'metal')]
    inside=[(lid,'gold'),(l.screen_parts()[1].rotate([0,180,0]).translate([0,0,30.4]),'board')]
    inside+=[(s,'black') for s in l.installed_keys(assembled=False)]
    canvas=Image.new("RGB",(2400,2090),"white")
    d=ImageDraw.Draw(canvas)
    def label(x,y,st,sz,weight='Regular',color='#193145',limit=1090):
        f=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+weight+'.ttf',sz)
        assert d.textlength(st,font=f)<limit,st
        d.text((x,y),st,font=f,fill=color,anchor='lt')
    label(80,45,'Mini DGX Spark   /   Assembly views',64,'Bold',limit=1600)
    label(1760,67,'v7.6    /    85 × 85 × 35 mm',38,'Bold','#11686B')
    def panel(i,title,parts,az,el,one,two):
        x=80+1160*(i%2);y=160+915*(i//2)
        label(x,y,title,40,'Bold','#11686B')
        pic=render([(m.manifold_to_trimesh(s),c) for s,c in parts],az,el)
        canvas.paste(pic,(x,y+60))
        label(x,y+774,one,32,'Bold')
        label(x,y+822,two,31)
    panel(0,'01    Front grille',exterior,-63,24,
          'Slide the thick panel down the wide front rails.',
          'The 2 mm cells have 1 mm walls. The lid holds the panel in.')
    panel(1,'02    USB-C opening',exterior,107,15,
          'Try the compact 12.2 × 6.6 mm opening first.',
          'Use the 13 × 7.5 mm rear if the cable housing catches.')
    panel(2,'03    Controller and driver seats',inner,-83,62,
          'USB faces away from you. The ESP32 sits on the right.',
          'Seat the leads first. Press the two short front keys down.')
    panel(3,'04    Underside of lid',inside,-74,58,
          'Slide the lid magnets inward from the left and right edges.',
          'Lower the display face-down. Slide in all four black forks.')
    d.line((80,1983,2320,1983),fill='#9BAFB2',width=2)
    label(80,2010,'CAD preview   /   Teal indicates simplified boards. Wires omitted. Verify the physical fit before powering on.',32,limit=2240)
    canvas.save('Spark-v7.6-Assembly.png')
if __name__=='__main__':sheet()
