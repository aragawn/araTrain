# Wheel sensor

A magnet wheel for the A3144E hall sensor that measures speed. It clamps round a 25 mm axle in two halves, so the wheels and bearings stay on. A key printed in the upper half's bore sits in the axle's 6 × 2.6 mm keyway, so the wheel can't slip round. Eight slots every 45°, each holding two magnets stacked together for a stronger field, the main firmware's default (set the count in the app under Settings > Wheel sensor).

- **Magnet ring:** 56 mm across, with the magnets in closed slots under a 0.8 mm skin. A 3 × 1.8 mm slot behind each magnet, on the bolt side, lets you push it out with a pin or a small flat screwdriver.
- **Clamp collar:** 46 mm across, beside the ring, with two M3 clamp screws.
- **Width:** about 27 mm along the axle, including the 3 mm cover.

## Files

| File | What it is |
|---|---|
| `stl/lower.stl`, `stl/upper.stl` | The two hub halves, standing on the magnet ring's outer face |
| `stl/cap_2x.stl` | One half of the magnet cover. Print two: the halves are identical |
| `stl/sensor_box.stl`, `stl/sensor_lid.stl` | The box for the Hall sensor module, and its lid |
| `stl/test_axle.stl` | A 25 mm test axle with the keyway, as long as the holder is wide, for bench testing: an 11.9 mm hex hole runs right through, a tight push onto a 12 mm nut, and a bolt in a drill can spin it. Print it standing on one end, 5 walls, 100 % infill |
| `wheel-sensor-print.3mf` | All the printed parts (both hub halves, two cover halves, the sensor box and its lid) on one plate, with their settings, for Bambu Studio, OrcaSlicer or PrusaSlicer |
| `wheel-sensor-assembly.step` | The whole assembly, with the axle, magnets, screws, nuts and the sensor box, for CAD |
| `source/` | The design files (Partdown): `main.asm` and its parts. `hub.part` has the sizes as named settings: axle diameter, ring and collar sizes, magnet size, pocket clearance |

## Printing

PETG, or ASA for more heat and sun resistance. **Turn supports off**: nothing needs them.

- **Hub halves** stand on the magnet ring's outer face, the face where the slots open, as the STLs and the 3MF lay them. The slots then print straight up, and each ends in a 45° roof that builds without support. Don't lay the halves on their split face, because the slots would come out as sideways tunnels.
- **Cover halves** lie flat.
- **Sensor box** stands on its base, and the **lid** prints upside down, on its top.

Settings:

- **Hub halves:** 4 walls, 40 % infill.
- **Cover halves:** 3 walls, 100 % infill, so they stay flat.
- **Sensor box:** 3 walls, 40 % infill. **Lid:** 3 walls, 100 % infill.

The 3MF already has these settings.

## Parts to buy

| Qty | Part | Where |
|---|---|---|
| 16 | Neodymium block magnet 10 × 5 × 2 mm (N35–N42), magnetised through the 2 mm | Two stacked in each of the ring's 8 slots |
| 2 | M3 × 20 socket cap screw (ISO 4762) | Clamp, through the collar |
| 2 | M3 nut, nylon-insert preferred | Clamp, in the lower half's hex traps |
| 4 | M3 × 25 socket head cap screw (ISO 4762) | Cover, through the hub |
| 4 | M3 nut | Cover, in the hex recesses on the bolt-side face |
| 1 | Cyanoacrylate or epoxy | To hold the magnets in their slots |
| 1 | A3144 Hall sensor module, KY-003 style (about 18.5 × 15 mm board) | In the sensor box |
| 2 | M3 screws to suit the surface you mount on | Sensor box ears |
| 2 | M2.5 × 8 socket head cap screw (ISO 4762) | Sensor box lid, threading into the posts' 2.1 mm pilot holes |
| 1 | 3-pin female header plug (2.54 mm pitch) on a 3-core lead | Plugs onto the module, out through the box wall |

## Assembly

1. **Mark the poles.** Mark the south pole of every magnet: the A3144E only switches on south. A compass's north end points at a south pole.
2. **Fit the magnets.** Snap them together in pairs first: a pair that sticks has both magnets the same way round, so their fields add. Slide one pair into each slot from the outer face, the side away from the clamp bolts, with the south face toward the rim. Glue them in.
3. **Fit the nuts.** Push the four M3 nuts into the hex recesses on the bolt-side face, and the two clamp nuts into the traps in the lower half.
4. **Clamp it on.** Put the upper half on with its key in the axle's keyway, then the lower half under it. Fit the two M3 × 20 clamp screws. Their heads and nuts sit inside the collar, so nothing stands proud of the spinning hub. Tighten them evenly until the 0.6 mm gap closes and the wheel won't turn on the axle.
5. **Fit the cover.** Fit the two cover halves over the slots, with their splits lined up with the hub's, and screw them on with the four M3 × 25 socket head screws. Their heads sit on the cover's face.
6. **Check it after use.** Re-check the clamp screws after the first few runs, because PETG slowly gives under clamping and they can loosen.

## Sensor box

A small box for the Hall sensor module, about 34 × 20 × 14 mm with the lid, plus an ear each side for an M3 screw. Its base screws flat to a surface beside the wheel, and its end wall looks at the magnet ring's rim. That end wall is only 1.2 mm thick, and a small dot on it marks where the sensor sits.

The box is sized for a KY-003 style board of 18.5 × 15 × 1.6 mm. Boards vary, so measure yours: `sensor_box.part` has the board's length, width and thickness as settings.

1. **Bend the sensor.** Bend the A3144's legs so it stands at the end of the board, with its marked face pointing straight off the board's end.
2. **Check the plug.** The box expects the module's 3 pins to point off the board's end, in a right-angle header whose black plastic is about 2.5 mm thick, so the plug lies flat. Push the 3-pin plug on.
3. **Fit it.** Lay the board on the two ledges, with the sensor's marked face against the thin end wall. A dab of hot glue behind the sensor holds it there.
4. **Close it.** Lay the plug in the slot in the far end wall, so it sticks out of the box, and screw the lid down with the two M2.5 socket head screws. The lid's tongue closes the slot just above the plug without pressing on it, and two pegs hold the board on its ledges. If a part on your board is in a peg's way, trim the peg.
5. **Mount it.** Screw the base to a flat surface on the axlebox, so the box moves with the axle and the rim can't hit it when the springs move. Line the dot up with the middle of the magnet ring, and set the end wall **2.5–3 mm** from the rim.
6. **Route the lead** away from the spinning hub, and clip it down, so a tug can't pull the plug off.

At 3 mm, the sensor is about 5 mm from the magnets (the box wall plus the rim's 0.8 mm skin). With two magnets stacked in each slot, that should be comfortably within an A3144E's switching range. Check it switches cleanly at every magnet before relying on it: turn the wheel by hand and watch the main board's LED flash purple on each one. If it misses any, close the gap.

Enter your wheel's diameter and the number of magnets in the app under Settings > Wheel sensor (main firmware v2.7; older firmware assumes a 5" wheel and 8 magnets). Speed and distance come straight from these, so measure the diameter across the tread carefully: 1 % out on the diameter is 1 % out on speed and distance.

Have someone qualified check the design before it's used on a ride-on loco.
