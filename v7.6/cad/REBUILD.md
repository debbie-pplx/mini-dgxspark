# Rebuild and verification

Run from the cad directory. Use Python with the listed dependencies and a Linux Bambu Studio AppImage extracted to /tmp/studio/squashfs-root (or use --studio). The original palette and legacy utilities in model.py are reference only. The Bambu profile mapping in this version targets the gold, gray, ivory and black build.

1. Run `python build76.py` and `python testplate.py`. These regenerate mesh data and manifests, not printer jobs.
2. Run `python locks76.py`, `python electronics76.py`, and `python lid76.py`. Never run with assertions disabled. The base and lamp tests are integrated in build76.
3. Run `python package76.py manifest.json --work /tmp/spark-full --combined-only --out Release`. Repeat with gauges.json, /tmp/spark-checks and FinalGauges. Use panelcheck.json without --combined-only and with its own output folder to get the alternate wide rear.
4. Run `python audit_gray.py Release/*.3mf FinalGauges/*.3mf PanelCheck/Alt-Wide.3mf`. This checks the archived extrusions against cell locations rather than predicting physical surface finish.

The shell and lid need no support material in the supplied orientation. Inspect the short bridges over slots, the top of each magnet pocket and the downward lamp bores after printing. The side entrances have intentional interference; the ideal solids alone do not validate retention.
