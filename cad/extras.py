from model import *
from badge import S,art
def save(name,items):
    batch=[]
    for title,group,x,y in items:
        meshes=[]
        for n,k,m in group:
            t=manifold_to_trimesh(m)
            assert t.is_volume,n
            meshes.append((n,k,t))
        batch.append((title,(x,y),meshes))
    path=out/(name+'.3mf')
    export_multicolor_3mf(batch,path)
    assert all(t.is_volume for t in trimesh.load(path).geometry.values())
# Leave a narrow shoulder at the front, clear of the outer pixel centers.
frame=rounded_box(48.8,25,6,.8)
for x in (-12.05,12.05):
    frame-=m3d.Manifold.cylinder(6,11.70,quality=128).translate([x,0,.8])
    frame-=m3d.Manifold.cylinder(8,11.3,quality=128).translate([x,0,-1])
frame-=rounded_box(5.4,5,9,.4).translate([0,11.5,-1])
save('06A-Jewel-holder',[('Twin Jewel',[('Twin Jewel','charcoal',frame)],128,128)])
manifold_to_trimesh(frame).export('Twin Jewel.stl')
holder=frame.rotate([-90,0,0]).translate([0,-32.1,15.6])
pieces=[holder,build_chassis()[0][2],lid()[0][2].rotate([0,180,0]).translate([0,0,30.4]),pin(1.5,5.4).rotate([90,0,0]).translate([-26.6,-31.6,USBC_Z])+pin(1.9,1).rotate([-90,0,0]).translate([-26.6,-31.6,USBC_Z])]
pieces += [m3d.Manifold.cylinder(4.5,11.501,quality=128).rotate([-90,0,0]).translate([x,-30.6,15.6]) for x in (-12.05,12.05)]
pieces+=downlights()+esp_parts()+magnets()
for x in (-12.05,12.05):
    for dx,dz in [(-2,-4),(-2.3,4),(2,-4),(2,4)]:
        pieces.append(rounded_box(3,3,3,.3).rotate([-90,0,0]).translate([x+dx,-26.1,15.6+dz]))
    for dx,dz,ang in [(0,0,0),(0,8,0),(6.9,4,60),(6.9,-4,120),(0,-8.2,180),(-6.9,-4,240),(-6.9,4,300)]:
        pixel=rounded_box(5,5,.7,.01).rotate([0,0,ang]).rotate([-90,0,0]).translate([x+dx,-31.3,15.6+dz])
        assert abs((pixel^holder).volume())<1e-7

pieces+=[rounded_box(20,25,9,.5).translate([-16,11,4.8]),pin(5,16).translate([-16,-13,4.8])]+screen_parts()
for a,b in combinations(pieces,2):assert abs((a^b).volume())<1e-6,(a.bounding_box(),b.bounding_box(),(a^b).bounding_box())
badge=[]
for n,k,m in build_front_grille():
    part=m.translate([30.6,0,0])^rounded_box(18.6,26,6,.6)
    if part.volume()>.001:badge.append((n,k,part))
save('00-Badge',[('Badge',badge,128,128)])
shell=build_chassis()[0][2]
# Exact front-left corner mirrored in print X for the upside-down lid.
corner=(shell^box(-43,-31,-39.1,-23,0,29)).translate([37,31,0])
tab=(lid()[0][2]^box(31,43,-39.1,-23,0,7)).translate([-37,31,0])
testpad=rounded_box(17,9,3.2,1)
for sign,d in [(-1,4.15),(1,4.35)]:
    testpad-=magnet_cut(d).translate([4*sign,0,1])
    for j in range(2+sign):
        testpad-=pin(.65,4).translate([4*sign+2*(j-(1+sign)/2),-4.5,-.2])
save('00-Magnet-test',[('Body corner',[('Corbel 4.25','sand',corner)],115,128),('Lid corner',[('Lid socket 4.25','sand',tab)],141,128),
    ('1 notch 4.15 - 3 notches 4.35',[('Alternative bores','sand',testpad)],128,108)])
mock=shell^rounded_box(34,66,29,.3).translate([12,6.1,0])
# Full-depth plug gauge with the rear panel's aperture. Align flat faces.
trim=rounded_box(32,28.6,2.2,.6)-rounded_box(13.0,7.5,4,2.2).translate([0,6.95,-1])
save('00-Fit-check',[('Board cradle',[('Cradle','sand',mock)],65,110),('Plug face',[('Plug','sand',trim)],145,80),('Holder',[('Twin Jewel','charcoal',frame)],145,131)])
save('00-Full-tray',[('Chassis',build_chassis(),128,128)])
cut=rounded_box(34,36,8,.25).translate([0,-25.7,0])
edge=(shell^cut)+(rounded_box(34,4.6,6,.2).translate([0,-41.4,0]))
rim=diffuser()^cut
stand=foot()^box(-17,17,-27,-7.7,0,6)
save('00-Halo-test',[('Chassis section',[('Edge','sand',edge)],74,154),('Diffuser section',[('Lens','lime',rim)],128,154),('Base section',[('Foot','charcoal',stand)],182,145)])
svg=f"""<svg xmlns="http://www.w3.org/2000/svg" width="{179.7*S}mm" height="{946.4*S}mm" viewBox="0 0 179.7 946.4"><g transform="translate(179.7 0) rotate(90)"><path fill="#76B900" d="{art['Eye_Mark']}"/><path fill="#363630" d="{art['NVIDIA']}"/></g></svg>"""
(out/'Badge-1to1.svg').write_text(svg)

# 1, 2, 3 edge notches identify thickness after removal.
coupons=[]
for i,t in enumerate((.4,.6,.8),1):
    strip=rounded_box(22,22,t,1.5)
    for j in range(i):
        strip-=pin(1.35,2).translate([4*(j-(i-1)/2),11,-.5])
    coupons.append((f'{t} mm',(i-2)*28+128,strip))
save('00-Ivory-light-test',[(name,[('Ivory '+name,'lime',piece)],pos,128) for name,pos,piece in coupons])
