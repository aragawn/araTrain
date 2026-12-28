# Controller enclosure

Printed boxes for the main board and the sound board. Each board sits on four posts at its corner holes, and the two boxes screw together end to end, with the sound board plugged onto the main board's header. The controller box can also be used on its own, with the end panel closing its open end.

- **Controller box:** about 104 × 107 × 38 mm with the lid. Open at its right end.
- **Sound box:** about 104 × 107 × 38 mm with the lid. Open at its left end. Joined, the pair are about 216 mm long.
- **Wire slots:** one long slot along each row of terminals, open at the top so the wires drop in. Tongues on the lid close each slot down to an 11 mm opening above the board. There are openings for both Nano ESP32s' USB-C sockets, the sound board's I2C header and microSD card, and the amplifier's wires.
- **Mounting:** two screw ears each side of each box.
- **End panel:** closes the controller box when the sound box isn't fitted. A hood covers the header's pins, which stick out 6 mm past the end.

The parts on the boards are drawn as simple blocks at about their height. The boxes allow 25 mm above each board. Check that your tallest parts fit, and that the sound box's slots line up with your amplifier's terminals and microSD card, before printing.

## Files

| File | What it is |
|---|---|
| `stl/controller_box.stl`, `stl/controller_lid.stl` | The main board's box and lid |
| `stl/sound_box.stl`, `stl/sound_lid.stl` | The sound board's box and lid |
| `stl/end_panel.stl` | Closes the controller box's open end when it's used on its own |
| `enclosure-print-plate-1.3mf` … `-3.3mf` | The parts laid out on three plates |
| `enclosure-assembly.step` | Both boxes joined, with stand-in boards, for CAD |
| `source/` | The design files (Partdown): `main.asm` and its parts. Board size, gaps, wall thickness, post height and room above the board are named settings in `enclosure_base.part` |

## Printing

PETG, or ASA for more heat resistance. No supports: the boxes print on their bases, and the lids and end panel on their outer faces. Lid posts hang from the walls on 45° wedges, which print without support. 3 walls, 25 % infill.

## Parts to buy

| Qty | Part | Where |
|---|---|---|
| 8 | M3 × 6 screws | Boards to their posts (they thread into 2.5 mm pilot holes) |
| 8 | M3 × 8 screws | Lids to their posts |
| 4 | M3 × 16 socket head screws and M3 nuts | Joining the boxes, through both boxes' end blocks into the nut traps on the controller box (the end panel takes M3 × 12 screws into the same nuts) |
| 8 | Screws to suit the surface | Through the ears |

## Assembly

1. **Fit the boards.** Screw each board onto its four posts.
2. **Join the boxes.** Push the sound box onto the controller box's open end, so the sound board's socket goes onto the main board's header. Drop M3 nuts into the traps on the controller box's end blocks, and screw the boxes together through both blocks.
3. **Wire up.** Lay the wires into the slots from above.
4. **Fit the lids.** Screw them on. Their tongues close the slots over the wires.
5. **Mount it.** Screw the ears to the loco.
