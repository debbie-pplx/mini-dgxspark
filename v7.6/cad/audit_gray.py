"""Check actual sliced Spark 7.6 panel toolpaths, not just the CAD.

Usage: python audit_gray.py 02-Panels.3mf [Alt-Wide.3mf] [00-Grille.3mf]
Requires numpy, opencv-python, trimesh, shapely 2. Does not import model.py.

Section each archived gray mesh to find all nominal 2 mm holes. On every
layer through that mesh require: (1) each hole lies inside its own enclosed
gray perimeter (32 px/mm raster topology); (2) no positive-extrusion move,
of ANY material, impinges on its 1.70 mm central disc. The second check uses
segment distances minus the commanded bead radii, not raster measurements.
This models nominal extrusion geometry only, not ooze, shrinkage or heat.
"""

import argparse
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

import cv2
import numpy as np
import shapely as sh
import trimesh
from scipy.spatial import cKDTree


def metadata(node, key):
    return node.find(f"metadata[@key='{key}']").get("value")


def targets(archive, plate, info, config):
    """Map panel cross-sections to the slicer's plate-local coordinates."""
    model = ET.fromstring(archive.read("3D/3dmodel.model"))
    for inst in plate.findall("model_instance"):
        oid = metadata(inst, "object_id")
        obj = config.find(f"object[@id='{oid}']")
        for part in obj.findall("part"):
            label = metadata(part, "name")
            if label not in ("foam", "Cellular grille", "Gray"):
                continue
            slot = part if part.find("metadata[@key='extruder']") is not None else obj
            if metadata(slot, "extruder") != "2":
                raise ValueError(f"{label} not assigned to A2")
            name = metadata(obj, "name")
            bbox, = [o["bbox"] for o in info["bbox_objects"] if o["name"] == name]
            pid = part.get("id")
            comp = model.find(f".//{{*}}object[@id='{oid}']/{{*}}components/"
                              f"{{*}}component[@objectid='{pid}']")
            path = next(v for k, v in comp.attrib.items() if k.endswith("}path"))
            doc = ET.fromstring(archive.read(path.lstrip("/")))
            geom = doc.find(f".//{{*}}object[@id='{pid}']/{{*}}mesh")
            verts = np.array([[float(v.get(k)) for k in "xyz"] for v in geom.find("{*}vertices")])
            faces = [[int(f.get("v" + k)) for k in "123"] for f in geom.find("{*}triangles")]
            for item in (comp, model.find(f".//{{*}}item[@objectid='{oid}']")):
                matrix = np.fromstring(item.get("transform"), sep=" ").reshape(4, 3)
                verts = verts @ matrix[:3] + matrix[3]
            # Studio's multi-plate build coordinates include bed offsets;
            # use each full-outline panel's actual plate-local first-layer bbox.
            verts[:, :2] += (np.reshape(bbox, (2, 2)).mean(0) -
                             (verts[:, :2].min(0) + verts[:, :2].max(0)) / 2)
            mesh = trimesh.Trimesh(verts, faces)
            low, high = mesh.bounds.copy()
            if not mesh.is_volume or not np.allclose(np.r_[low[:2], high[:2]], bbox, atol=.01):
                raise ValueError(f"{name}: cannot align gray mesh to bed")
            section = mesh.section([0, 0, 1], [0, 0, (low[2] + high[2]) / 2])
            contours = [sh.Polygon(q[:, :2]) for q in section.discrete]
            centers = np.array([q.centroid.coords[0] for q in contours if 3.39 < q.area < 3.42])
            expected = {"foam": (135,), "Cellular grille": (103, 106)}.get(label)
            if label == "Gray" and abs(low[2]) < .001:
                # Single-color coupon: use the first Z level on the hole walls,
                # not the solid backing that shares the same mesh and filament.
                h = np.linalg.norm(verts[:, :2] - centers[0], axis=1)
                low[2] = verts[(h > .99) & (h < 1.10), 2].min()
                if not np.isclose(low[2], .6, atol=.001):
                    raise ValueError("Unexpected coupon backing")
                expected = (63,)
            if not len(centers) or (expected and len(centers) not in expected):
                raise ValueError(f"{name}: unexpected hole count {len(centers)}")
            yield name, low, high, centers


def arc(start, end, args, cw):
    """Approximate I/J arcs with <=0.002 mm sagitta, if fitting is enabled."""
    cx, cy = start[0] + args["I"], start[1] + args["J"]
    r = math.dist(start, (cx, cy))
    a = math.atan2(start[1] - cy, start[0] - cx)
    b = math.atan2(end[1] - cy, end[0] - cx)
    turn = -1 if cw else 1
    sweep = turn * (((b - a) * turn) % math.tau or math.tau)
    n = max(2, math.ceil(abs(sweep) * math.sqrt(r / .016)))
    for j in range(1, n):
        theta = a + j * sweep / n
        yield cx + r * math.cos(theta), cy + r * math.sin(theta)
    yield end


def layers(stream, first_tool):
    """Bambu Studio absolute XY, relative E; ignore retract/wipe/purge."""
    tool, pos, width, z, active = first_tool, (0., 0.), None, None, False
    paths = []
    for raw in stream:
        line = raw.decode("utf-8").strip()
        if line.startswith("; Z_HEIGHT:"):
            if z is not None:
                yield z, np.asarray(paths, dtype=float).reshape(-1, 6)
            z, paths = float(line.split(":")[1]), []
        elif line.startswith("; LINE_WIDTH:"):
            width = float(line.split(":")[1])
        elif line.startswith(("; start printing object", "; OBJECT_ID:")):
            # Single-object plates omit the start/stop object labels.
            active = True
        elif line.startswith(("; stop printing object", "; FEATURE: Prime tower", "; FEATURE: Custom")):
            active = False
        elif match := re.match(r"^T(\d+)\b", line):
            tool = int(match.group(1))
        elif active and line.startswith(("G91", "M82")):
            raise ValueError(f"Unsupported positioning: {line}")
        elif active and line.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
            words = line.partition(";")[0].split()
            args = {w[0]: float(w[1:]) for w in words[1:] if w[0] in "XYEIJ"}
            end = args.get("X", pos[0]), args.get("Y", pos[1])
            if args.get("E", 0) > 0 and ("X" in args or "Y" in args):
                if width is None or not 0 < width < 2:
                    raise ValueError(f"Unexpected width {width}")
                cmd = words[0]
                steps = arc(pos, end, args, cmd == "G2") if cmd in ("G2", "G3") else [end]
                for point in steps:
                    paths.append((*pos, *point, width, tool))
                    pos = point
            pos = end
    if z is not None:
        yield z, np.asarray(paths, dtype=float).reshape(-1, 6)


def check_layer(segments, low, high, centers):
    # Keep every segment whose expanded bounds can touch this panel.
    xy = segments[:, :4].reshape(-1, 2, 2)
    keep = ((xy.max(1) >= low[:2] - 1) & (xy.min(1) <= high[:2] + 1)).all(1)
    pts = sh.points(centers)
    lines = sh.linestrings(xy[keep])
    i, j = sh.STRtree(lines).query(pts, predicate="dwithin", distance=2.)
    diam = np.full(len(pts), np.inf)
    np.minimum.at(diam, i, 2 * sh.distance(pts[i], lines[j]) - segments[keep, 4][j])

    # Slightly under-rasterize to avoid falsely closing discontinuous walls.
    scale = 32
    origin = low[:2] - 1
    shape = np.ceil((high[:2] + 1 - origin) * scale).astype(int)
    mask = np.ones(shape[::-1], dtype=np.uint8)
    gray = segments[keep & (segments[:, 5] == 1)]
    # Sample the narrowest bridge between each pair of 3 mm-pitch cells.
    # This tests commanded extrusion coverage, not inter-bead fusion.
    pairs = cKDTree(centers).query_pairs(3.01, output_type="ndarray")
    mids = sh.points(centers[pairs].mean(1))
    beads = sh.linestrings(gray[:, :4].reshape(-1, 2, 2))
    mi, bi = sh.STRtree(beads).query(mids, predicate="dwithin", distance=.6)
    gaps = np.full(len(mids), np.inf)
    np.minimum.at(gaps, mi, sh.distance(mids[mi], beads[bi]) - gray[bi, 4] / 2)
    if not len(gaps) or gaps.max() > .005:
        raise ValueError(f"Check gray web midpoints: {len(gaps)} sampled, "
                         f"{(gaps > .005).sum()} outside bead coverage by >5 microns")
    points = np.rint((gray[:, :4] - np.tile(origin, 2)) * scale).astype(int)
    widths = np.maximum(1, np.floor(gray[:, 4] * scale).astype(int) - 2)
    for (x, y, u, v), w in zip(points.tolist(), widths.tolist()):
        cv2.line(mask, (x, y), (u, v), 0, w)
    count, labels = cv2.connectedComponents(mask, connectivity=8)
    ids = labels[tuple(np.rint((centers - origin) * scale).astype(int).T[::-1])]
    unique = np.bincount(ids, minlength=count)[ids] == 1
    valid = unique & (ids != 0) & (ids != labels[0, 0]) & np.isfinite(diam) & (diam >= 1.70)
    return valid, diam


def run(path):
    results = []
    with zipfile.ZipFile(path) as archive:
        config = ET.fromstring(archive.read("Metadata/model_settings.config"))
        for plate in config.findall("plate"):
            key = "Metadata/plate_" + metadata(plate, "plater_id")
            info = json.loads(archive.read(key + ".json"))
            panels = list(targets(archive, plate, info, config))
            if not panels:
                continue
            settings = json.loads(archive.read("Metadata/project_settings.config"))
            if settings["filament_colour"][1].upper() != "#919395":
                raise ValueError("Unexpected A2 color")
            data = {name: [] for name, *_ in panels}
            prev = 0.
            with archive.open(key + ".gcode") as gcode:
                for z, paths in layers(gcode, info["first_extruder"]):
                    for name, low, high, centers in panels:
                        if low[2] < (z + prev) / 2 < high[2]:
                            if not 0 < z - prev <= .21:
                                raise ValueError(f"{name}: unexpected layer gap at Z={z}")
                            valid, diam = check_layer(paths, low, high, centers)
                            data[name].append((z, valid, diam))
                            if not valid.all() and len(data[name]) == 1:
                                print(f"{name}: Z={z}, failed centers: {centers[~valid][:6]}")
                    prev = z
            for name, low, high, centers in panels:
                rows = data[name]
                if not rows or rows[0][0] > low[2] + .25 or rows[-1][0] < high[2] - .15:
                    raise ValueError(f"{name}: missing gray layers")
                ok = np.logical_and.reduce([row[1] for row in rows])
                dmin = np.minimum.reduce([row[2] for row in rows])
                print(f"{path.name}: {name}: {ok.sum()}/{len(ok)} distinct openings across "
                      f"{len(rows)} layers (Z={rows[0][0]}..{rows[-1][0]} mm), "
                      f"modeled center disc min/median {dmin.min():.3f}/{np.median(dmin):.3f} mm")
                results.append(ok.all())
    if not results or not all(results):
        raise ValueError(f"{path}: incomplete or failed panel check")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    cv2.setNumThreads(1)
    for filename in parser.parse_args().files:
        run(filename)
