# Mini DGX Spark v7.8 · Textured front

Use this front instead of the v7.6 or v7.7 front, with the v7.6 shell, lid and rear. It slides into the front rails from above, logo on the left when viewed from outside. Lower the lid to capture it. No glue, screws or separate mesh. Do not force a binding panel.

![CAD preview, not a physical print](Spark-v7.8-Front.png)

1. Spark-v7.8-Grain.3mf — 28 × 16 mm center sample. Basic Gray (A2), 15 min 55 s, 1.36 g. Inspect the cooled upper face under angled light. Look for a uniform fine grain without loose dots, strings or rough blobs. The sample does not check rail fit or color changes.
2. Spark-v7.8-Front.3mf — complete replacement front. Silk+ Gold (A1), Basic Gray (A2), Matte Ivory White (A3). 1 h 56 min 57 s, 24.63 g including changes. Both estimates use P2S, 0.4 mm, textured PEI, 0.12 mm High Quality. Print flat as supplied.

The solid center has 0.60 mm nominal peak-to-valley relief. No exposed ivory diffuser or central glow. The badge opening and separate base halo remain. This is not porous metal or a ventilation panel. Check actual appearance, badge brightness, fit and operating temperature before unattended use. No physical testing is claimed.

## Rebuild

From this directory use the v7.6 CAD dependencies plus SciPy. Set PYTHONPATH to the sibling v7.6/cad directory (v7.6-Office/cad in Project Files). Run `python front78.py sample` and `python front78.py front`, then package each generated JSON with v7.6's package76.py using separate output folders. Use the packaged projects in prints, not the raw intermediate 3MFs. The inherited internal color keys are remapped during packaging; check A1 gold, A2 gray and A3 ivory.
