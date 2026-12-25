# Mini DGX Spark · v7.6 fit prototype

USB-powered, 85 × 85 × 35 mm (3.35 × 3.35 × 1.38 in). No battery, adhesive or threaded plastic. The front and rear panels slide down and are captured by the closed lid. The black keys and the underside latch are the snap parts. The magnetic lid is removable, not a carrying handle.

**Revised fit build · 25 December 2026.** If you downloaded the first v7.6 kit, replace the gold shell, lid and ESP gauge. Use the new magnet samples: one square, one rounded. The earlier v7.6 panels, black parts and halo are unchanged. Do not mix v7.5 and v7.6 shell or lid parts.

![Front grille, rear port, electronics seats and lid magnet directions](Spark-v7.6-Assembly.png)

## Choose a print

| Bambu Studio project | Plates | Estimated time | Filament |
|---|---:|---:|---:|
| Start-here-v7.6.3mf | 4 independent tests | 3 h 06 min | 24.4 g |
| Mini-DGX-Spark-v7.6-P2S.3mf | 4 full-build plates | 10 h 05 min | 107.4 g |
| Alt-Wide.3mf | 1 optional replacement rear | 1 h 28 min | 16.0 g |

These are slicer estimates, not measured print times. The full project includes the compact rear. Do not print both rear panels unless you want a spare.

## Start here

Open Start-here-v7.6.3mf in Bambu Studio. Use a P2S, 0.4 mm nozzle, textured PEI, 0.12 mm High Quality. Confirm AMS A1 Silk+ Gold, A2 Basic Gray, A3 Matte Ivory White, A4 Basic Black. Each test plate uses one color. Print only the checks you need. Don't scale the model.

1. **Ports and magnet samples, gold.** Try the actual unplugged cable in the smaller opening (12.2 × 6.6 mm), then the larger one (13 × 7.5). The molding must slide freely, not just the metal tip. Check the real connection on the board gauge before choosing a rear panel.
2. **Grille sample, gray.** The 2 mm rounded cells have 1 mm webs. Inspect the face after cooling: distinct rims, no strings joining opposite sides, no glossy collapsed corners. A solid backing is intentional; these are recesses, not all through-vents. If the sample smears, stop before printing the fascias. Check the selected gray PLA profile, nozzle cleanliness and part cooling, then calibrate flow for that spool. The sample differs from the finished panels in color changes and cooling time.
3. **Board gauges, gold.** Use the controller cradle with its removable compact rear strip and the separate face-down screen frame. Try the board before wiring it. The metal port should center without bending the board. A plugged cable must reach its normal seated depth without flexing the PCB or pushing the fascia out. Check the actual glass, ribbon fold, switches, solder tails and visible area.
4. **Keys, black.** Try the two ESP keys and four display forks. No tool or pressure on glass should be required. The test keys can be reused. If a key whitens, binds or shaves plastic, stop. Do not force it or use glue.

### Choose the rear panel with the actual cable

With power disconnected, first plug into the bare ESP32 and note the fully seated position. Remove the cable. Fit the board and both keys in the gold cradle. Slide either gold port strip from plate 1 into the rear guides with the opening high, all the way down. Hold the board flat; the test cradle has no lid. Try inserting and removing the same cable several times. Check both plug orientations. A metal tip passing through the hole is not enough: the plastic shoulder may need to enter up to 4.35 mm before the plug seats.

Start with the compact strip. With the cable out, slide the strip gently to each side and try again. If it catches, center the strip by hand, never by levering the cable against the jack. Prefer the wide rear if only the centered compact strip works. If the wide strip also binds, stop before printing the panels. A wider hole cannot fix a recessed connector if the cable's shoulder flares too early.

### Magnetic retention test

Use two 4 × 2 mm discs and the two small tiles. The square one represents the shell, the rounded one the lid. With the thin roof uppermost, slide the discs through the side entrances (3.94 mm shell, 3.89 mm lid). Check for attraction through the two roofs with a 0.2 mm nonmagnetic spacer to represent the lid gap. The metal faces are nominally 1.16 mm apart when pulled together. Allow for separate test magnets: the pockets are not designed for routine disc removal.

The detents alone retain the discs with the case open. Hold each empty half over a tray with the mouths facing down and gently tap it before installing electronics. Reject any magnet that moves toward the opening, a split or sagging roof, a weak closure or a fit requiring a tool. Check all eight seats individually, not just the samples. Repeat after several opening cycles. Never power a unit with a loose magnet. Keep magnets and small parts away from children and pets; swallowed magnets are an emergency.

## Full four-plate project

| Plate | Parts | Estimate |
|---|---|---:|
| 1 · Gold | Shell and matching lid | 4 h 46 min |
| 2 · Multicolor | Front grille and compact rear panel | 3 h 55 min |
| 3 · Black | Foot, twin light carrier, three short keys, two long-toe keys and four display forks | 59 min |
| 4 · Ivory | Halo | 26 min |

Plate 3 includes a full set of keys. Alt-Wide.3mf replaces just the rear panel for larger plugs. If using that option, skip the compact rear in Studio and re-slice the front alone. Keep the backing against the plate. Existing v7.5 fascia dimensions are retained, so the new fascias can also be tried in the v7.5 rails.

## Assembly, unplugged

Use the matching revised shell, lid and ESP gauge. The revised lid has four small tabs next to its magnet pockets, with the slot openings facing the left and right edges. The ESP key seats in the revised shell and its gauge sit 0.50 mm lower than in the first v7.6 files. The panels, base, halo and black keys did not change.

1. Dry-fit the empty case first. Mark the polarity of all four pairs before loading. In the shell, push each disc from the interior toward the nearest front or rear wall. On the upside-down lid, slide each disc from the nearest left or right edge toward the center. Do not press through the thin roofs. The closed case walls block the lid exits, and the four small lid tabs cover the shell exits. Check the case closes flush without pushing down.
2. Fit optional 3 mm downlights lens-first from the inside, before installing boards. Each bore has three small pressure ribs. Press the flange, not the leads. Insulate solder joints and route wires clear of the sliding base slots. Front badge and rear indicator sleeves are optional; leave them empty unless the actual lamps have independent secure retention.
3. Place the ivory ring around the black foot, flat lens on the ledge. Start 5 mm toward the USB side from the locked position. Insert all four keys from underneath, slide toward the grille until the latch returns, then tug back gently. To release, push the underside paddle away from the large opening toward its stop and slide toward USB. Do not lever the foot off.
4. Seat the two light boards in the black cassette with emitters facing the grille. Hold their backs and lower the cassette notch-down into the front guides. Four rear pads keep the boards seated. Leave the cassette out if not using those lights.
5. Seat the driver board and capacitor. The two keys with long toes go on the driver, one at the front left and one at the rear right. Their toes must land on bare PCB. One short key holds the capacitor at its left edge. Never press a component or wire under a key.
6. Route any under-board leads before seating the ESP32. Lower it straight down, header pins down and USB toward the rear cutout. Use low-profile side-exit soldered leads at the last two pins of each row near the port; tall rigid plugs there are not covered. Push the two remaining short keys down at the front corners, toes toward the PCB, straight legs in the slots, sprung legs outside. Pull the keys vertically to release. Check the board stays seated when the cable is removed.
7. With the lid face-down on a clean surface, lower the display face-down onto its PCB seats. Slide one fork through each eye from the outside, rib up, tips toward the board. Pull by the outer rib to remove. The stock outward-facing header and a rigid plug are not assumed to fit. Use a low-profile downward connection or direct leads; do not bend pins against the glass. Leave an insulated service loop so the lid can be lifted without pulling solder joints.
8. Slide the thick grille down the wide front rails and the thin USB panel down the rear rails, decorated faces out. Both should land on their ledges. Lower the lid vertically without trapping wires. To open, unplug first, steady the body, lift at the rear notch and support the tethered lid. Use the foot on the desk; don't rest the case on the cable or glass.

## Wire clearance and first opening

With the grille toward you, the open space to the right of the ESP32 is for the loose display leads. Keep them away from the outer lamp sockets, the panel grooves and the four magnet stops. The checked space alongside the controller is 5 mm wide by 33 mm long, with 7.2 mm of height below the display plug. The narrow route across the floor under the controller is only 3 mm wide by 1.2 mm high. Use it only for leads that lie flat; it is not a tunnel for an entire eight-wire harness.

Before applying power, hold the lid just above its seats and check the wires fold into the right bay without tension or a sharp kink. Look for contact between the screen components and the ESP32 shield. The magnets must not be used to squeeze the lid shut. Unplug and lift the lid straight up only as far as the slack permits, supporting it by hand. If the board rises with the lid, or a wire pulls on the header, stop and reroute. Printed clearances can differ from the model, especially if the case is turned on its side.

## Limits of the fit check

The display model assumes a 76.4 × 34.5 × 1.6 mm PCB with glass projecting 1.35 mm toward the window. The ESP check uses a 26 × 54 mm PCB plus connector and header envelopes, not a 54 mm overall module. Compact boot model: centered 11.4 × 5.8 mm, rounded corners. The driver allowance is 20 × 25 × 9 mm with a 1.6 mm PCB and two bare 3.6 × 2.8 mm edge zones centered 3 and 17 mm from the left edge. Capacitor: Ø10 × 16 mm. These are CAD assumptions, not measurements of the assembled hardware.

The modeled vertical gap between the controller shield and the display electronics is 0.30 mm at 0.30 mm controller rise. At an extra test lift of 0.55 mm, only 0.05 mm remains. This is not a manufacturing tolerance. If the lid rocks or presses on a component, do not force it closed.

Clearance and sliced toolpaths do not establish snap force, magnet strength, vibration resistance, cable bend radius, thermal behavior or printed dimensional accuracy. Before power, verify retention over a tray, insulated leads, correct wiring, no conductor under a clip and no interference through repeated opening and closing. Stop if any part moves freely or requires force.
