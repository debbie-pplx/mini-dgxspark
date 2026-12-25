# Rebuild and verification

Run from the cad directory. Use Python with the listed dependencies and a Linux Bambu Studio AppImage extracted to /tmp/studio/squashfs-root (or use --studio). The original palette and legacy utilities in model.py are reference only. The Bambu profile mapping in this version targets the gold, gray, ivory and black build.

1. Run `python build76.py` and `python testplate.py`. These regenerate mesh data and manifests, not printer jobs.
2. Run `python locks76.py`, `python electronics76.py`, and `python lid76.py`. Never run with assertions disabled. The base and lamp tests are integrated in build76.
3. Run `python package76.py manifest.json --work /tmp/spark-full --combined-only --out Release`. Repeat with gauges.json, /tmp/spark-checks and FinalGauges. Use panelcheck.json without --combined-only and with its own output folder to get the alternate wide rear.
4. Run `python audit_gray.py Release/*.3mf FinalGauges/*.3mf PanelCheck/Alt-Wide.3mf`. This checks the archived extrusions against cell locations rather than predicting physical surface finish.
5. Run `python audit_rails.py Release/*.3mf` and `python audit_usb.py` to verify the archived rail fit and the modeled boot/receiver stack. The latter distinguishes unrestricted translation from manual alignment; neither test validates the actual connector.
6. Run `python audit_magnets.py Release/*.3mf FinalGauges/*.3mf` on the updated projects. It checks the commanded pocket center and throat and counts layers over the center. The printed fit and retention force require physical tests.
7. Run `python audit_stack.py` for the screen lift envelope, controller offsets, display-key paths and routing space. This checks parallel translations, not simultaneous board tilt, extreme latch displacement, cable stiffness or real solder joints.
8. Run `python audit_kit.py . Release/*.3mf FinalGauges/*.3mf PanelCheck/Alt-Wide.3mf` from the rebuilt CAD folder. This compares per-part mesh vertices and triangle counts, the plate assignments, profiles and embedded G-code checksums. Add `--reports` followed by the three corresponding Studio result.json paths in the same order to cross-check sliced filament usage, towers, bed bounds and warnings.

The shell and lid need no support material in the supplied orientation. Inspect the short bridges over slots, the top of each magnet pocket and the downward lamp bores after printing. The side entrances have intentional interference; the ideal solids alone do not validate retention.

To regenerate the assembly sheet, run `python views76.py` with the Lato Regular and Bold fonts installed under /usr/share/fonts/truetype/lato. Copy Spark-v7.6-Assembly.png beside README.md. The views are CAD projections, not photographs.
