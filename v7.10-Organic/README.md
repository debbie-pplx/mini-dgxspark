# Mini DGX Spark v7.10 · Original grille, refined

This is a front-only option for the v7.6 Office shell. Keep the v7.6 lid, electronics mounts, base and rear. The image compares CAD, not two physical prints.

![First grille and revised grille](Spark-v7.10-Comparison.png)

## Printing

1. Open prints/Spark-v7.10-Sample.3mf. Print flat in A2 Basic Gray. This 26 × 16 mm patch uses 129 center openings, a solid backing, and no color changes. Check the cooled face under angled light: look for separated rims and no wisps or blobs across the openings. It is not a fit gauge or a complete test of edge cells, brightness or multicolor printing.
2. Open prints/Spark-v7.10-Front.3mf for the replacement. Confirm A1 Silk+ Gold, A2 Basic Gray, A3 Matte Ivory White, A4 Basic Black. Both files use a P2S with 0.4 mm nozzle, textured PEI and 0.12 mm High Quality, flat back down, without supports. Do not scale or iron the front. The full panel uses 40 filament changes.
3. Unplug the case, lift the lid carefully without pulling the display wires, and slide out the existing panel. Insert the replacement from above in the wide front rails with the badge on the left when viewed from outside. Stop if it binds. Close the lid to capture it; no adhesive or screws. Test the light after the wiring and lid are secure.

## Design and verification

The 555 profiles in profiles.json are the small section contours of the original v7.3 Plate 2 gray mesh at 2 mm above the plate. The revision rounds sharp corners, widens narrow internal sections where space permits and uses a short 0.24 mm flare. It keeps the original black backing, ivory light diffuser, handles and badge. These openings are not through-vents. The outer envelope stays 80 × 28.6 × 4.6 mm.

The clearance check uses each profile's inscribed-circle center. It subtracts half the slicer's commanded bead width from the nearest toolpath distance, doubles that radius and takes the smallest result across the 34 grille layers. This is a geometric proxy, not a measured diameter. The 0.4 mm comparison mark is not a guarantee of printability. It cannot predict heat buildup, actual extrusion width, strings or how the diffuser will look.

## Rebuilding

Use the sibling v7.6/cad modules (v7.6-Office/cad in Project Files) with Shapely 2.1 or newer on PYTHONPATH. Run in a scratch copy of this folder. Run python refine.py sample and python refine.py front, then package each JSON separately using v7.6's package76.py. Use the checked projects in prints, not the raw intermediates. Run python inspect_paths.py prints/*.3mf to check the archived toolpaths. Slice summaries contain the times and material estimates.
