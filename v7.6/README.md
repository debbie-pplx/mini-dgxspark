# Mini DGX Spark · v7.6 fit prototype

USB-powered, 85 × 85 × 35 mm (3.35 × 3.35 × 1.38 in). No battery, adhesive or threaded plastic. The front and rear panels slide down and are captured by the closed lid. The black keys and the underside latch are the snap parts. The magnetic lid is removable, not a carrying handle.

## Start here

Open Start-here-v7.6.3mf in Bambu Studio. Use a P2S, 0.4 mm nozzle, textured PEI, 0.12 mm High Quality. Confirm AMS A1 Silk+ Gold, A2 Basic Gray, A3 Matte Ivory White, A4 Basic Black. Each test plate uses one color. Print only the checks you need. Don't scale the model.

1. **Ports and magnet samples, gold.** Try the actual unplugged cable in the smaller opening (12.2 × 6.6 mm), then the larger one (13 × 7.5). The molding must slide freely, not just the metal tip. Check the real connection on the board gauge before choosing a rear panel.
2. **Grille sample, gray.** The 2 mm rounded cells have 1 mm webs. Inspect the face after cooling: distinct rims, no strings joining opposite sides, no glossy collapsed corners. A solid backing is intentional; these are recesses, not all through-vents. If the sample smears, stop before printing the fascias. Check the selected gray PLA profile, nozzle cleanliness and part cooling, then calibrate flow for that spool. The sample differs from the finished panels in color changes and cooling time.
3. **Board gauges, gold.** Use the controller cradle with its removable compact rear strip and the separate face-down screen frame. Try the board before wiring it. The metal port should center without bending the board. A plugged cable must reach its normal seated depth without flexing the PCB or pushing the fascia out. Check the actual glass, ribbon fold, switches, solder tails and visible area.
4. **Keys, black.** Try the two ESP keys and four display forks. No tool or pressure on glass should be required. The test keys can be reused. If a key whitens, binds or shaves plastic, stop. Do not force it or use glue.

### Magnetic retention test

Use two 4 × 2 mm discs and the two small tiles. Insert from the side with the thin roof uppermost. Check for attraction through the two roofs with a 0.2 mm nonmagnetic spacer to represent the lid gap. The metal faces are nominally 1.16 mm apart when pulled together. The 3.94 mm entry uses two small friction detents; tightness and bridge sag depend on the print. Reject a split roof, loose disc, weak closure or a fit requiring a tool. Verify retention again on the assembled, unpowered case over a tray. Do not use loose magnets near electronics. Keep magnets and small parts away from children and pets; swallowed magnets are an emergency.

## Full four-plate project

Mini-DGX-Spark-v7.6-P2S.3mf contains 1 gold shell and matching lid, 2 multicolor panels, 3 black foot, twin light carrier and keys, 4 ivory halo. Plate 3 includes a full set of keys. Alt-Wide.3mf replaces just the rear panel for larger plugs. If using that option, skip the compact rear in Studio and re-slice the front alone. Keep the backing against the plate. Existing v7.5 fascia dimensions are retained, so the new fascias can also be tried in the v7.5 rails. Use the v7.6 shell, lid, light carrier, foot, halo and keys together; do not mix generations for those.

## Assembly, unplugged

1. Dry-fit the empty case first. After testing the tiles, mark polarity before side-loading four matched pairs of magnets into the lid and shell, working from inside toward each corner. Never leave a loose magnet in the case.
2. Fit optional 3 mm downlights lens-first from the inside, before installing boards. Each bore has three small pressure ribs. Press the flange, not the leads. Insulate solder joints and route wires clear of the sliding base slots. Front badge and rear indicator sleeves are optional; leave them empty unless the actual lamps have independent secure retention.
3. Place the ivory ring around the black foot, flat lens on the ledge. Start 5 mm toward the USB side from the locked position. Insert all four keys from underneath, slide toward the grille until the latch returns, then tug back gently. To release, push the underside paddle away from the large opening toward its stop and slide toward USB. Do not lever the foot off.
4. Seat the two light boards in the black cassette with emitters facing the grille. Hold their backs and lower the cassette notch-down into the front guides. Four rear pads keep the boards seated. Leave the cassette out if not using those lights.
5. Seat the driver board and capacitor. The two keys with long toes go on the driver, one at the front left and one at the rear right. Their toes must land on bare PCB. One short key holds the capacitor at its left edge. Never press a component or wire under a key.
6. Lower the ESP32 straight down, header pins down and USB toward the rear cutout. Use low-profile soldered leads near the port; tall jumper housings are not covered. Push the two remaining short keys down at the front corners, toes toward the PCB, straight legs in the slots, sprung legs outside. Pull the keys vertically to release. Check the board cannot rock or lift when the cable is removed.
7. With the lid face-down on a clean surface, lower the display face-down onto its PCB seats. Slide one fork through each eye from the outside, rib up, tips toward the board. Pull by the outer rib to remove. The stock outward-facing header and a rigid plug are not assumed to fit. Use a low-profile downward connection or direct leads; do not bend pins against the glass. Leave an insulated service loop so the lid can be lifted without pulling solder joints.
8. Slide the thick grille down the wide front rails and the thin USB panel down the rear rails, decorated faces out. Both should land on their ledges. Lower the lid vertically without trapping wires. To open, unplug first, steady the body, lift at the rear notch and support the tethered lid. Use the foot on the desk; don't rest the case on the cable or glass.

## Limits of the fit check

The display model assumes a 76.4 × 34.5 × 1.6 mm PCB with glass projecting 1.35 mm toward the window. The ESP check uses a 26 × 54 mm PCB plus connector and header envelopes, not a 54 mm overall module. Compact boot model: centered 11.4 × 5.8 mm, rounded corners. The driver allowance is 20 × 25 × 9 mm with a 1.6 mm PCB and two bare 3.6 × 2.8 mm edge zones centered 3 and 17 mm from the left edge. Capacitor: Ø10 × 16 mm. These are CAD assumptions, not measurements of the assembled hardware.

Clearance and sliced toolpaths do not establish snap force, magnet strength, vibration resistance, cable bend radius, thermal behavior or printed dimensional accuracy. Before power, verify retention over a tray, insulated leads, correct wiring, no conductor under a clip and no interference through repeated opening and closing. Stop if any part moves freely or requires force.
