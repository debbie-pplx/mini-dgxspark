# Mini DGX Spark

The [v7.6 fit prototype](v7.6/) adds a compact USB opening, rounded grille cells, removable board retainers and a slide-lock base. Start with the [P2S fit tests](v7.6/prints/Start-here-v7.6.3mf) before printing the full enclosure. Physical validation is pending.

## Previous revision · v7.5

An 85 × 85 × 35 mm USB-C powered desk enclosure for an ESP32 and a 2.13-inch e-ink display. The front grille and rear panel slide into the gold shell from above. Bottom ledges support them, and the magnetic lid keeps them from sliding back out. Neither panel needs glue or screws.

**Prototype status:** The CAD clearance checks and P2S slicing passed. The printed rail fit, lid closure and USB-C cable fit still need hands-on testing. Start with the small rail test rather than the full shell.

![Four assembly views showing the test rails, front grille, USB-C panel and closed lid](docs/Spark-v7.5-Assembly.png)

## Print order

Open the [Bambu Studio projects](prints/) on a Bambu Lab P2S with a 0.4 mm nozzle and textured PEI plate. Check filament assignments before printing: A1 Silk+ Gold, A2 Basic Gray, A3 Matte Ivory White, A4 Black PLA.

1. **Plate 2 — front and rear panels.** Reuse the existing v7.3 panels if already printed. Otherwise select Plate 2 in the [two-plate project](prints/Mini-DGX-Spark-v7.5-Plates-1-and-2-P2S.3mf).
2. **[Rail test](prints/00-Panel-Rail-Test-v7.5-P2S.3mf)** — about 28 minutes and 5 g of gold. Try the grille in the wider groove and the rear panel in the narrower one. Both should seat without force. These strips test the panel edges, not the full assembly.
3. **Plate 1 — matching v7.5 shell and lid.** Select Plate 1 only in the two-plate project. Estimated time: 3 h 52 min, 54 g. Do not mix this shell with the old lid.
4. **[Plate 3](prints/03-Black-Base-and-Jewel-P2S.3mf)** holds the black foot and twin LED holder. **[Plate 4](prints/04-Ivory-Halo-P2S.3mf)** holds the ivory halo. Both are unchanged.

## Assembly

- With power disconnected, seat the two-ring light holder behind the front slots. Align the front logo with the small light hole. Slide both panel edges down together, decorative faces outward.
- Align the rear opening with the USB-C notch. Seat the ESP32 on the rails and test the cable before closing the lid. Unplug before removing the rear panel.
- Check the lid with the display, header and wires in place. Stop if there is resistance. The design assumes a low-profile cable route. Do not force the lid against the glass or connector.
- Dry-fit eight 4 × 2 mm disc magnets in the four matching pairs of pockets. Check polarity before bonding the magnets. The lid notch faces the rear.
- The foot locates on two pegs. Use thin adhesive to secure it and removable tape for the halo, open channel facing the shell.

## CAD and verification

Run from the repository root in a Python virtual environment:

```sh
python -m pip install -r cad/requirements.txt
mkdir -p build && cd build
python ../cad/model.py
python ../cad/extras.py
python ../cad/check75.py
```

The scripts generate geometry in the working directory and check nominal electronics clearances, panel travel and retention against the combined 3MF. The generated geometry is not a substitute for the configured P2S files in `prints/`. The CAD uses the Office palette by default; set `SPARK_PALETTE=Original` for the alternative colors in the model generator.

This is an independent enclosure project, not NVIDIA hardware. NVIDIA names and marks belong to their respective owner.
