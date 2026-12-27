# Wheel sensor

A magnet wheel for the A3144E hall sensor that measures speed. It clamps round a 25 mm axle in two halves, so the wheels and bearings stay on. A key printed in the upper half's bore sits in the axle's 6 × 2.6 mm keyway, so the wheel can't slip round. Eight magnets every 45°, the main firmware's default (set the count in the app under Settings > Wheel sensor).

- **Magnet ring:** 56 mm across, with the magnets in closed slots under a 0.8 mm skin. A 3 × 1.8 mm slot behind each magnet, on the bolt side, lets you push it out with a pin or a small flat screwdriver.
- **Clamp collar:** 46 mm across, beside the ring, with two M3 clamp screws.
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

PETG, or ASA for more heat and sun resistance. **Turn supports off**: nothing needs them.

- **Hub halves** stand on the magnet ring's outer face, the face where the slots open, as the STLs and the 3MF lay them. The slots then print straight up, and each ends in a 45° roof that builds without support. Don't lay the halves on their split face, because the slots would come out as sideways tunnels.
- **Cover halves** lie flat.

Settings:

- **Hub halves:** 4 walls, 40 % infill.
- **Cover halves:** 3 walls, 100 % infill, so they stay flat.

The 3MF already has these settings.

## Parts to buy

| Qty | Part | Where |
|---|---|---|
| 8 | Neodymium block magnet 10 × 5 × 2 mm (N35–N42), magnetised through the 2 mm | In the ring's slots |
| 2 | M3 × 20 socket cap screw (ISO 4762) | Clamp, through the collar |
| 2 | M3 nut, nylon-insert preferred | Clamp, in the lower half's hex traps |
| 4 | M3 × 25 countersunk screw (ISO 10642) | Cover, through the hub |
| 4 | M3 nut | Cover, in the hex recesses on the bolt-side face |
| 1 | Cyanoacrylate or epoxy | To hold the magnets in their slots |

## Assembly

1. **Mark the poles.** Mark the south pole of every magnet: the A3144E only switches on south. A compass's north end points at a south pole.
2. **Fit the magnets.** Slide them into the slots from the outer face, the side away from the clamp bolts, with the south face toward the rim. Glue them in.
3. **Fit the nuts.** Push the four M3 nuts into the hex recesses on the bolt-side face, and the two clamp nuts into the traps in the lower half.
4. **Clamp it on.** Put the upper half on with its key in the axle's keyway, then the lower half under it. Fit the two M3 × 20 clamp screws. Their heads and nuts sit inside the collar, so nothing stands proud of the spinning hub. Tighten them evenly until the 0.6 mm gap closes and the wheel won't turn on the axle.
5. **Fit the cover.** Fit the two cover halves over the slots, with their splits lined up with the hub's, and screw them on with the four M3 × 25 screws.
6. **Check it after use.** Re-check the clamp screws after the first few runs, because PETG slowly gives under clamping and they can loosen.

## Sensor

- **Gap:** set the A3144E 3–4 mm from the rim. Through the rim's 0.8 mm skin, the magnets are then about 3.8–4.8 mm from the sensor, which is still well inside its switching range.
- **Mounting:** fit the sensor on the axlebox, so it moves with the axle. A sensor fixed to the frame can be hit by the rim when the springs move.
- **Wiring:** clip the sensor lead away from the spinning hub.

Enter your wheel's diameter and the number of magnets in the app under Settings > Wheel sensor (main firmware v2.7; older firmware assumes a 5" wheel and 8 magnets). Then run the wheel calibration on the Gauges screen to fine-tune it.

Have someone qualified check the design before it's used on a ride-on loco.
