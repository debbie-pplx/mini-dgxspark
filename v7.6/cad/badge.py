import xml.etree.ElementTree as ET
from svgpathtools import parse_path
import numpy as np, manifold3d as md
from pathlib import Path
source=Path(__file__).with_name("nvidia-logo-black.svg")
art={node.get("id"):node.get("d") for node in ET.parse(source).getroot() if node.get("d")}
S=.021
def convert(name):
    polygons=[]
    for path in parse_path(art[name]).continuous_subpaths():
        vertices=[]
        for seg in path:
            for t in np.arange(0,1,1/(1 if type(seg).__name__=="Line" else 16)):
                z=seg.point(t)
                vertices.append([-26.6-(z.imag-89.85)*S,6.95-(z.real-135.85)*S])
        polygons.append(vertices)
    result=md.CrossSection()
    for v in polygons:
        a=md.CrossSection([v])
        if a.area()==0:a=md.CrossSection([v[::-1]])
        result=(result-a)+(a-result)
    if name=="Eye_Mark":
        from shapely.geometry import Polygon
        from shapely.geometry.polygon import orient
        parts=[]
        for v in result.to_polygons():
            q=Polygon(v).buffer(-.009,join_style=2)
            if q.is_empty:continue
            for piece in getattr(q,'geoms',[q]):
                if piece.area>.002:parts.append(np.asarray(orient(piece).exterior.coords)[:-1])
        result=md.CrossSection(parts)
    return result
def paths():return convert("Eye_Mark"),convert("NVIDIA")
