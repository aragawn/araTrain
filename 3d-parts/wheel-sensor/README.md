# Wheel sensor

A magnet wheel for the A3144E hall sensor that measures speed. It clamps round a 25 mm axle in two halves, so the wheels and bearings stay on. Eight magnets every 45°, as the main firmware expects (`MAGNETS = 8`).

- **Magnet ring:** 56 mm across, with the magnets in closed slots under a 0.8 mm skin. A 1.8 mm hole behind each slot, on the bolt side, lets you push a magnet out with a pin.
- **Clamp collar:** 46 mm across, beside the ring.
- **Width:** about 27 mm along the axle, including the 3 mm cover.

## Files

| File | What it is |
|---|---|
| `stl/lower.stl`, `stl/upper.stl` | The two hub halves, laid flat on their split faces |
| `stl/cap_2x.stl` | One half of the magnet cover. Print two: the halves are identical |
| `wheel-sensor-print.3mf` | All four printed parts (both hub halves and two cover halves) on one plate, with their settings, for Bambu Studio, OrcaSlicer or PrusaSlicer |
| `wheel-sensor-assembly.step` | The whole assembly, with the axle, magnets, screws and nuts, for CAD |
| `source/` | The design files (Partdown): `main.asm` and its parts. `hub.part` has the sizes as named settings: axle diameter, ring and collar sizes, magnet size, pocket clearance |

## Printing

PETG, or ASA for more heat and sun resistance. Print every part on its split face, with no supports.

- **Hub halves:** 4 walls, 40 % infill.
- **Cover halves:** 3 walls, 100 % infill, so they stay flat.

The 3MF already has these settings.

## Parts to buy

| Qty | Part | Where |
|---|---|---|
| 8 | Neodymium block magnet 10 × 5 × 2 mm (N35–N42), magnetised through the 2 mm | In the ring's slots |
| 2 | M4 × 25 socket cap screw (ISO 4762) | Clamp, through the collar |
| 2 | M4 nut, nylon-insert preferred | Clamp, in the lower half's hex traps |
| 4 | M3 × 25 countersunk screw (ISO 10642) | Cover, through the hub |
| 4 | M3 nut | Cover, in the hex recesses on the bolt-side face |
| 1 | Cyanoacrylate or epoxy | To hold the magnets in their slots |

## Assembly

1. **Mark the poles.** Mark the south pole of every magnet: the A3144E only switches on south. A compass's north end points at a south pole.
2. **Fit the magnets.** Slide them into the slots from the outer face, the side away from the clamp bolts, with the south face toward the rim. Glue them in.
3. **Fit the nuts.** Push the four M3 nuts into the hex recesses on the bolt-side face, and the two M4 nuts into the traps in the lower half.
4. **Clamp it on.** Put the halves round the axle and fit the two M4 screws. Tighten them evenly until the 0.6 mm gap closes and the wheel won't turn on the axle.
5. **Fit the cover.** Fit the two cover halves over the slots, with their splits lined up with the hub's, and screw them on with the four M3 × 25 screws.
6. **Check it after use.** Re-check the clamp screws after the first few runs, because PETG slowly gives under clamping and they can loosen.

## Sensor

- **Gap:** set the A3144E 3–4 mm from the rim. Through the rim's 0.8 mm skin, the magnets are then about 3.8–4.8 mm from the sensor, which is still well inside its switching range.
- **Mounting:** fit the sensor on the axlebox, so it moves with the axle. A sensor fixed to the frame can be hit by the rim when the springs move.
- **Wiring:** clip the sensor lead away from the spinning hub.

The firmware assumes a 5" wheel. Use the app's wheel calibration to correct for your wheel's real size.

Have someone qualified check the design before it's used on a ride-on loco.
