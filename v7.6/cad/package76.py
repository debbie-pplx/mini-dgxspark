#!/usr/bin/env python3
"""Build P2S projects with Bambu Studio, re-open, slice and check every plate.

python package76.py manifest.json --out P2S-Ready --work /tmp/pack76run

Example (paths relative to the manifest; omit combined for singles only):
{"combined":"Spark-P2S.3mf", "plates":[
  {"name":"01-Gold", "parts":[["shell.stl",1],["Gold lid.stl",1]]},
  {"name":"02-Panels", "raw":"panels.3mf", "tower":[175,190]},
  {"name":"03-Black", "parts":[["foot.stl",4]]},
  {"name":"04-Ivory", "parts":[["Halo.stl",3]]},
  {"name":"00-Fit", "parts":[["Gauge.stl",1]], "combine":false}]}

raw accepts model.export_multicolor_3mf assemblies, NOT a sliced project.
Source-order map defaults to [4,2,1,3] (Black, Gray, Gold, Ivory).
Optional 'process' overrides at manifest or plate level use Studio keys.
All members of a combined project must share a single process.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

AMS = [
    ("Bambu PLA Silk+ @BBL P2S", "#F4A925"),
    ("Bambu PLA Basic @BBL P2S", "#919395"),
    ("Bambu PLA Matte @BBL P2S", "#F3EFDE"),
    ("Bambu PLA Basic @BBL P2S", "#272624"),
]
BED = "Textured PEI Plate"
QUALITY = {
    "curr_bed_type": BED, "wall_generator": "arachne", "enable_support": "0",
    "outer_wall_line_width": "0.4", "top_surface_line_width": "0.4",
    "outer_wall_speed": ["45"] * 3, "outer_wall_acceleration": ["1200"] * 3,
    "top_surface_speed": ["40"] * 3, "top_surface_acceleration": ["1200"] * 3,
    "resolution": "0.006", "enable_prime_tower": "1", "flush_into_infill": "0",
    "flush_into_objects": "0",
}
MODEL = "3D/3dmodel.model"
RELS = "3D/_rels/3dmodel.model.rels"
SETTINGS = "Metadata/project_settings.config"
CONFIG = "Metadata/model_settings.config"
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PROD = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
ET.register_namespace("p", PROD[1:-1])


def require(ok, message):
    if not ok:
        raise ValueError(message)


def profile(root, kind, name):
    data = json.loads((root / "resources/profiles/BBL" / kind / (name + ".json")).read_text())
    base = profile(root, kind, data.pop("inherits")) if "inherits" in data else {}
    for include in data.pop("include", []):
        base.update(profile(root, kind, include))
    return {**base, **data}


def read_project(path):
    with zipfile.ZipFile(path) as archive:
        return {n: archive.read(n) for n in archive.namelist()}


def write_project(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for key, val in files.items():
            archive.writestr(key, val)


def xml(root, namespace=None):
    if namespace:
        ET.register_namespace("", namespace)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def meta(node, key, default=None):
    item = node.find(f"metadata[@key='{key}']")
    return item.get("value") if item is not None else default


def set_meta(node, key, value):
    node.find(f"metadata[@key='{key}']").set("value", str(value))


def assignments(obj):
    default = meta(obj, "extruder")
    return (meta(obj, "name"), tuple(sorted(
        (meta(p, "name"), int(meta(p, "extruder", default))) for p in obj.findall("part")
    )))


def remap_raw(src, dst, mapping):
    require(sorted(mapping) == [1, 2, 3, 4], "map must be a permutation of 1..4")
    files = read_project(src)
    model = ET.fromstring(files[MODEL])
    cfg = ET.fromstring(files[CONFIG])
    base = model.find(".//{*}basematerials")
    require(base is not None and len(base) == 4 and not cfg.findall("plate"),
            f"{src}: expected an unsliced model.export_multicolor_3mf file")
    reordered = list(base)
    for old, new in enumerate(mapping):
        reordered[new - 1] = base[old]
    base[:] = reordered
    for node in model.iter():
        for key in ("pindex", "p1", "p2", "p3"):
            if key in node.attrib:
                node.set(key, str(mapping[int(node.get(key))] - 1))
    for item in cfg.iter("metadata"):
        if item.get("key") == "extruder":
            item.set("value", str(mapping[int(item.get("value")) - 1]))
    # Use the first actual material as the assembly default, not a phantom
    # black tool on a group that contains no black.
    for obj in cfg.findall("object"):
        set_meta(obj, "extruder", meta(obj.find("part"), "extruder"))
    settings = json.loads(files[SETTINGS])
    settings["filament_colour"] = [c for _, c in AMS]
    files[SETTINGS] = json.dumps(settings)
    files[CONFIG] = xml(cfg)
    files[MODEL] = xml(model, CORE)
    write_project(dst, files)
    return [assignments(obj) for obj in cfg.findall("object")]


def studio(root, cwd, args, output):
    cwd.mkdir(parents=True)
    command = ["xvfb-run", "-a", str(root / "AppRun"), *map(str, args),
               "--outputdir", str(cwd), "--export-3mf", output]
    with (cwd / "studio.log").open("w") as log:
        proc = subprocess.run(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, timeout=1200)
    result = cwd / "result.json"
    report = json.loads(result.read_text()) if result.exists() else {}
    require(proc.returncode == 0 and report.get("return_code") == 0
            and report.get("error_string") == "Success." and (cwd / output).is_file(),
            f"{cwd}: {report.get('error_string', 'Studio failed')}; see studio.log and result.json")
    return report


def build(root, base, plate, printer, filaments, process):
    folder = plate["dir"]
    folder.mkdir()
    overrides = plate["quality"]
    proc = folder / "process.json"
    proc.write_text(json.dumps({**process, **overrides}))
    args = ["--load-settings", f"{printer};{proc}", "--load-filaments", ";".join(filaments),
            "--arrange", "1", "--orient", "0", "--allow-multicolor-oneplate"]
    require(bool(plate.get("parts")) != bool(plate.get("raw")), "Choose either parts or raw")
    if plate.get("raw"):
        mapped = folder / "assemblies.3mf"
        plate["expected"] = remap_raw(base / plate["raw"], mapped, plate.get("map", [4, 2, 1, 3]))
        args.append(mapped)
    else:
        parts = [(base / n, i) for n, i in plate["parts"]]
        require(all(n.suffix.lower() == ".stl" and i in range(1, 5) for n, i in parts),
                f"Expected [STL, 1..4] in {plate['name']}")
        plate["expected"] = [(n.name, ((n.name, i),)) for n, i in parts]
        args.extend(["--load-filament-ids", ",".join(str(i) for _, i in parts), *[n for n, _ in parts]])
    studio(root, folder / "export", args, "studio.3mf")
    files = read_project(folder / "export/studio.3mf")
    cfg = ET.fromstring(files[CONFIG])
    require(len(cfg.findall("plate")) == 1, f"Studio split {plate['name']} into multiple beds")
    set_meta(cfg.find("plate"), "plater_name", plate["name"])
    files[CONFIG] = xml(cfg)
    settings = json.loads(files[SETTINGS])
    # Set these AFTER arranging: Studio can replace a loaded tower with the
    # default near the edge of the plate, putting the G-code outside the bed.
    for axis, value in zip("xy", plate["tower"], strict=True):
        settings["wipe_tower_" + axis] = [str(value)]
    files[SETTINGS] = json.dumps(settings)
    write_project(folder / "input.3mf", files)


def combine(plates, dst):
    """Merge Studio's unsliced exports; keep original mesh transforms and IDs linked."""
    files = read_project(plates[0]["dir"] / "input.3mf")
    model = ET.fromstring(files[MODEL])
    resources = model.find("{*}resources")
    build_items = model.find("{*}build")
    rels = ET.fromstring(files[RELS])
    cfg = ET.fromstring(files[CONFIG])
    settings = json.loads(files[SETTINGS])
    cols = math.ceil(math.sqrt(len(plates)))
    stride = 256 * 1.2
    # New Studio object UUID prefixes also determine mesh filenames on export.
    # Regenerate across all plates so each object and part has its own prefix.
    object_num = len(resources)
    next_id = max(int(obj.get("id")) for obj in cfg.iter() if obj.tag in ("object", "part"))
    for i, plate in enumerate(plates[1:], 1):
        more = read_project(plate["dir"] / "input.3mf")
        source = ET.fromstring(more[MODEL])
        scfg = ET.fromstring(more[CONFIG])
        ids = {}
        for node in scfg.iter():
            if node.tag in ("object", "part"):
                next_id += 1
                ids[node.get("id")] = str(next_id)
                node.set("id", str(next_id))
        for obj in source.find("{*}resources"):
            object_num += 1
            obj.set("id", ids[obj.get("id")])
            obj.set(PROD + "UUID", f"{object_num:08x}" + obj.get(PROD + "UUID")[8:])
            components = obj.find("{*}components")
            old = components[0].get(PROD + "path")
            new = f"/3D/Objects/object_{object_num}.model"
            mesh = ET.fromstring(more[old.lstrip("/")])
            mesh.set("xmlns:BambuStudio", "http://schemas.bambulab.com/package/2021")
            for j, part in enumerate(mesh.find("{*}resources")):
                part.set("id", ids[part.get("id")])
                part.set(PROD + "UUID", f"{object_num:04x}{j:04x}" + part.get(PROD + "UUID")[8:])
            files[new.lstrip("/")] = xml(mesh, CORE)
            ET.SubElement(rels, rels[0].tag, Target=new, Id=f"rel-{object_num}", Type=rels[0].get("Type"))
            for j, comp in enumerate(components):
                require(comp.get(PROD + "path") == old, "Unexpected external mesh reference")
                comp.set(PROD + "path", new)
                comp.set("objectid", ids[comp.get("objectid")])
                comp.set(PROD + "UUID", f"{object_num:04x}{j:04x}" + comp.get(PROD + "UUID")[8:])
            resources.append(obj)
        for item in source.find("{*}build"):
            values = item.get("transform").split()
            values[9] = str(float(values[9]) + stride * (i % cols))
            values[10] = str(float(values[10]) - stride * (i // cols))
            item.set("transform", " ".join(values))
            item.set("objectid", ids[item.get("objectid")])
            item.set(PROD + "UUID", f"{int(item.get('objectid')):08x}" + item.get(PROD + "UUID")[8:])
            build_items.append(item)
        for obj in scfg.findall("object"):
            cfg.insert(len(cfg.findall("object")), obj)
        p = scfg.find("plate")
        set_meta(p, "plater_id", i + 1)
        for inst in p.findall("model_instance"):
            set_meta(inst, "object_id", ids[meta(inst, "object_id")])
            set_meta(inst, "identify_id", 10000 + int(meta(inst, "object_id")))
        cfg.insert(len(cfg) - 1, p)
        for axis, value in zip("xy", plate["tower"], strict=True):
            settings["wipe_tower_" + axis].append(str(value))
    model.set("xmlns:BambuStudio", "http://schemas.bambulab.com/package/2021")
    files[MODEL] = xml(model, CORE)
    files[RELS] = xml(rels, rels.tag[1:].split("}")[0])
    files[SETTINGS] = json.dumps(settings)
    files[CONFIG] = xml(cfg)
    for key in ("Metadata/cut_information.xml", "Metadata/filament_sequence.json"):
        files.pop(key, None)
    write_project(dst, files)


def check(archive, result, plates):
    with zipfile.ZipFile(archive) as z:
        settings = json.loads(z.read(SETTINGS))
        cfg = ET.fromstring(z.read(CONFIG))
        info = ET.fromstring(z.read("Metadata/slice_info.config"))
        beds = [json.loads(z.read(f"Metadata/plate_{i+1}.json")) for i in range(len(plates))]
        require(z.testzip() is None and all(z.getinfo(f"Metadata/plate_{i+1}.gcode").file_size > 0
                for i in range(len(plates))), "Missing or corrupt 3MF/G-code")
    require(settings["filament_colour"] == [c for _, c in AMS] and
            settings["filament_settings_id"] == [p for p, _ in AMS], "AMS profiles changed")
    require(settings["printer_model"] == "Bambu Lab P2S" and "256x256" in settings["printable_area"]
            and settings["nozzle_diameter"] == ["0.4"] and "P2S" in settings["machine_start_gcode"],
            "Incorrect P2S profile")
    for key, value in plates[0]["quality"].items():
        require(settings.get(key) == value, f"{key} was not retained: {settings.get(key)} vs {value}")
    require(math.isclose(result["layer_height"], float(plates[0]["quality"].get("layer_height", "0.12")),
                         abs_tol=1e-5), "Incorrect sliced layer height")
    objs = {o.get("id"): assignments(o) for o in cfg.findall("object")}
    require(len(plates) == len(cfg.findall("plate")) == len(result["sliced_plates"]), "Wrong plate count")
    rows = []
    for i, spec in enumerate(plates, 1):
        p = next(p for p in cfg.findall("plate") if meta(p, "plater_id") == str(i))
        r = next(r for r in result["sliced_plates"] if r["id"] == i)
        name = spec["name"]
        assigned = [objs[meta(m, "object_id")] for m in p.findall("model_instance")]
        require(meta(p, "plater_name") == name and Counter(assigned) == Counter(spec["expected"]),
                f"{name}: assignments changed: {assigned} vs {spec['expected']}")
        require(Counter(o["name"] for o in r["objects"]) == Counter(n for n, _ in assigned),
                f"{name}: missing or extra sliced object")
        slots = {slot for _, parts in assigned for _, slot in parts}
        used = {f["id"] for f in r["filaments"] if f["main_used_g"] > 0}
        require(slots == used, f"{name}: expected slots {slots}; slice used {used}")
        detail = next(p for p in info.findall("plate") if meta(p, "index") == str(i))
        require(meta(detail, "outside") == "false" and
                not any(o.get("skipped") == "true" for o in detail.findall("object")),
                f"{name}: object skipped or outside the bed")
        require({int(f.get("id")): f.get("color") for f in detail.findall("filament")
                 if f.get("used_for_object") == "true"} == {slot: AMS[slot-1][1] for slot in slots},
                f"{name}: sliced 3MF filament colors differ from manifest")
        bed = beds[i - 1]
        require(all(0 <= x <= 256 for x in bed["bbox_all"]), f"{name}: bed envelope exceeded")
        towers = [o["bbox"] for o in bed["bbox_objects"] if o["name"] == "wipe_tower"]
        changes = r["filament_change_times"]
        if len(slots) == 1:
            require(changes == 0, f"{name}: unexpected single-color changes")
        else:
            require(changes > 0 and len(towers) == 1 and r["feature_type_times"].get("Prime tower", 0) > 0,
                    f"{name}: missing AMS changes or tower")
        seconds = round(r["total_predication"])
        grams = round(sum(f["total_used_g"] for f in r["filaments"]), 3)
        require(seconds > 0 and grams > 0, f"{name}: empty slice")
        print(f"  {i} {name}: {seconds/60:.1f} min, {grams:.2f} g, {changes} changes,"
              f" slots {sorted(used)}, warning={r['warning_message']!r}", flush=True)
        rows.append(dict(id=i, name=name, seconds=seconds, grams=grams, changes=changes,
                         warning=r["warning_message"], assignments=assigned, filaments=r["filaments"],
                         layer_height_mm=float(settings["layer_height"]), tower_bbox_mm=towers,
                         first_layer_bbox_mm=bed["bbox_all"], support_used=meta(detail, "support_used") == "true",
                         objects=r["objects"], feature_type_times=r["feature_type_times"]))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--work", type=Path, default=Path("/tmp/pack76run"))
    ap.add_argument("--studio", type=Path, default=Path("/tmp/studio/squashfs-root"))
    ap.add_argument("--combined-only", action="store_true", help="Still export standalone gauges")
    ap.add_argument("--allow-warnings", action="store_true", help="Keep projects with slicer warnings")
    args = ap.parse_args()
    root = args.studio.resolve()
    base = args.manifest.resolve().parent
    out = args.out or base / "P2S-Ready"
    args.work.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="build-", dir=args.work.resolve()))
    print(f"Diagnostics: {work}", flush=True)
    manifest = json.loads(args.manifest.read_text())
    plates = manifest["plates"]
    require(plates, "No plates")
    printer = profile(root, "machine", "Bambu Lab P2S 0.4 nozzle")
    require("256x256" in printer["printable_area"], "Missing flattened P2S machine settings")
    printer["curr_bed_type"] = BED
    printer_path = work / "printer.json"
    printer_path.write_text(json.dumps(printer))
    process = profile(root, "process", "0.12mm High Quality @BBL P2S")
    filaments = []
    for i, (name, color) in enumerate(AMS, 1):
        cfg = profile(root, "filament", name)
        cfg["filament_colour"] = [color]
        fp = work / f"ams{i}.json"
        fp.write_text(json.dumps(cfg))
        filaments.append(str(fp))
    jobs = []
    combined = []
    for i, p in enumerate(plates, 1):
        p["dir"] = work / f"plate-{i}"
        p.setdefault("tower", [175, 190])
        p["quality"] = {**QUALITY, **manifest.get("process", {}), **p.get("process", {})}
        p["name"] = p["name"].removesuffix(".3mf")
        if manifest.get("combined") and p.get("combine", True):
            combined.append(p)
        if not args.combined_only or not p.get("combine", True):
            jobs.append((p["name"] + ".3mf", p["dir"] / "input.3mf", [p]))
    if manifest.get("combined"):
        require(combined and all(p["quality"] == combined[0]["quality"] for p in combined),
                "Combined projects need one shared process, and at least one plate")
        jobs.append((manifest["combined"].removesuffix(".3mf") + ".3mf", work / "combined.3mf", combined))
    else:
        require(not args.combined_only, "--combined-only needs combined in the manifest")
    names = [n for n, _, _ in jobs]
    require(len(set(names)) == len(names) and all(Path(n).name == n for n in names),
            "3MF filenames must be unique basenames")
    for p in plates:
        build(root, base, p, printer_path, filaments, process)
    if combined:
        combine(combined, work / "combined.3mf")
    summary = {}
    staged = []
    for i, (name, src, group) in enumerate(jobs, 1):
        print(f"Slicing {name}", flush=True)
        directory = work / f"slice-{i}"
        result = studio(root, directory, ["--slice", "0", src.resolve()], name)
        rows = check(directory / name, result, group)
        summary[name] = dict(seconds=sum(r["seconds"] for r in rows),
                             grams=round(sum(r["grams"] for r in rows), 3), plates=rows)
        staged.append(directory / name)
        (work / "summary.json").write_text(json.dumps(summary, indent=2))
    warnings = [p["warning"] for job in summary.values() for p in job["plates"] if p["warning"]]
    require(not warnings or args.allow_warnings,
            f"Review warnings before release (see {work}/summary.json): {warnings}")
    out.mkdir(parents=True, exist_ok=True)
    for src in [*staged, work / "summary.json"]:
        shutil.copy2(src, out / src.name)
    print(f"Checked {len(staged)} projects in {out}")


if __name__ == "__main__":
    main()
