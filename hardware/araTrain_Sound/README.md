# araTrain sound board (v1.4)

A 100 × 100 mm, two-layer, all through-hole board for the araTrain sound module and the aux 2 lamp. It plugs into
the right edge of the main board, so the two boards sit side by side as one 200 × 100 mm assembly. It can also run on
its own, on a cable.

Board corners are rounded to a 4 mm radius, concentric with the mounting holes (4 mm in from each edge). Use the same
radius, plus 0.3 to 0.5 mm clearance, for the inside corners of an enclosure.

## Status

**Routed, DRC clean.** Two-layer board with a GND fill on both sides. The fabrication files (Gerbers and drill
files) are in `gerbers/`, and the DRC report is in `DRC.rpt`. If you change the board, refill the zones (**B**), run DRC
again and re-plot the Gerbers.

## Layout

- **Left edge:** J2, the right-angle socket that takes the main board's J5.
- **Top:** J1 (the I²C header, lying along the top edge left of the Nano), the sound Nano (A1) and the microSD
  breakout (M1), card slot facing the right-hand edge.
- **Between J2 and the Nano**, top to bottom: the 12 V input filter C1 (+12V_RAW lead on the left) and L1
  (labels inside its ring), then C2 (470 µF, + lead on the right) and C3 (100 nF) above F1.
- **Middle:** the PCM5102A DAC (M2), header on the right (pin 1, SCK, at the bottom) and its 3.5 mm jack at the
  top-left end, with a cable-tie slot just above and just below it. The 4.4 mm gap between the Nano and the DAC is
  left clear for the DAC-to-amp audio cable. The board title and a drawing of the app's loco
  sit to its right.
- **Bottom right:** the MAX9744 amplifier (M3) on its 14-way socket, with the licence line under it along the bottom
  edge.
- **Bottom left:** the amp's I²C pull-ups (R3, R4) by the edge, and the aux 2 lamp circuit in an outline beside the
  amplifier. The fuse (F1) and LDD (U1) sit on the left of the outline, with J3 (LED 4) under them on the bottom
  edge, facing down; the transistor (Q1) and its resistors (R1, R2) sit on the right. That keeps the tall LDD away
  from the amplifier's audio input, so the DAC's cable and plug have room.

References are numbered by position, left to right and top to bottom, separately for each letter, as on the main
board.

Silkscreen: terminal names outside each block and pin labels inside; resistor and capacitor numbers inside the part
with the value centred above (R1 and R2 stand along the board and read up inside the body); the transistor's number
top left with its type reading up on the right; all text at least 0.8 mm.

## What's on the board

| Ref | Part | Notes |
|---|---|---|
| A1 | Arduino Nano ESP32 on 2 × 15 female headers | Runs araTrain_Sound.ino (v0.13): DAC on D5 / D6 / D7, microSD on D10–D13, main I²C on A4 / A5, amp I²C on A0 / A1, amp SHDN on D2, aux 2 lamp on D3 |
| J1 | I²C header (for cable use): GND, 3V3, SDA, SCL | Same order as the main board's J8. Pin 2 is the sound Nano's 3V3, so it can power a 3.3 V device. If you cable J1 to the main board's J8, leave the 3V3 wire out so the two boards' 3.3 V regulators never meet |
| J2 | Sullins PPTC081LGBN-RC right-angle 8-way female header (tin; gold: PPPC081LGBN-RC) | Takes the main board's J5: GND, GND, 12V, 12V, SDA, GND, SCL, GND |
| L1, C1 | Würth 7447462010 (1 µH, 8.5 A), 100 nF | 12 V input filter from J2 (C1 on the connector side) |
| C2, C3 | 470 µF 25 V electrolytic, 100 nF | Supply filtering for the amplifier and the Nano |
| M1 | Adafruit 254 microSD breakout, on an 8-way female header | Header order 5V, 3V, GND, CLK, DO, DI, CS, CD. Its regulator accepts 3.3–6 V, so the 5V pin is fed 3.3 V. Four 2.2 mm holes for M2 standoffs |
| M2 | PCM5102A DAC module, header soldered straight to the board | Header order SCK, BCK, DIN, LCK, GND, VIN. SCK is tied to GND; VIN from the sound Nano's 3.3 V. Its GND pin has its own AGND trace to the amp's AGND pin. **Bridge the solder jumpers on the back: 1L, 2L, 3H, 4L** (3H un-mutes it; unbridged it stays silent). **Without the MAX9744 fitted, its ground is floating:** wire the DAC's G (audio out) or GND pin to board ground, and remove that wire when the amp goes in |
| M3 | Adafruit MAX9744 amplifier (1752), 54 × 41 mm | Plugs into a 14-way socket (RIN LIN AGND SDA SCL Vi2c SHDN MUTE SYNCO SYNC AD1 AD2 GND VDD), held by M2.5 standoffs. Leave its AD1, AD2 and Analog jumpers open (I²C mode, address 0x4B). Audio in from M2's jack |
| R3, R4 | 4.7 k | Pull-ups on the amplifier's I²C bus (A0 / A1) |
| F1 | TR5 fuse, T500mA, in a Littelfuse 560-series socket | Aux 2 driver fuse, fed straight from J2's 12 V (the connector side of L1, net +12V_RAW) |
| U1 | Mean Well LDD-350L (pin style) | Aux 2 lamp driver; DIM switched by Q1 |
| Q1, R1, R2 | 2N3904, 4.7 k, 100 k | DIM switch on D3: base resistor and base pull-down |
| J3 | LED 4 | +, −: the LEDs for LED driver 4, for example two 1 W LEDs in series. **Floating loop: never join it to GND** |

**Aux 2 lamp.** The driver runs from 12 V, taken before L1 so its switching stays out of the amplifier's filtered
supply. 12 V drives up to about 9 V of LEDs: two 1 W white LEDs in series (about 6.5 V) are fine; three or more need
24 V. It draws about 0.2 A, through the main board's F4. The main controller (firmware v1.4 or later) sends the target
brightness over I²C (command 08), and the sound Nano fades to it with the same 500 Hz inverted PWM as the main board.
In the app, tick both "Lamp driver 4" and "Sound board" in Board build to get the Aux 2 button.

**Mounting the DAC.** The PCM5102A module has no mounting holes. Solder its header straight to the board, put a pad
of thick double-sided foam tape under the far end, and strap it down through the two cable-tie slots (3.2 × 1.4 mm,
in Edge.Cuts: ask your board maker to mill them) with a tie up to 2.8 mm wide. Use a right-angle 3.5 mm plug on a
short lead, and tie the lead down so it can't pull on the jack.

## Check before you order

- **The edge connector.** J5 (main board, Molex 90121-0128 header) and J2 (this board, Sullins PPTC081LGBN-RC
  socket) use KiCad's standard right-angle geometry: header body 1.5–4.04 mm and pins to 10.16 mm from the pad row;
  socket body 1.26–9.76 mm. That puts both connector faces on the board edges, so the boards butt together. Use the
  same plating on both (tin with tin, or gold PPPC081LGBN-RC with 90121-0768). A flat-lying socket like this one has
  its contacts about 1.27 mm above the board, which can sit a little lower than the header's pins: if both boards
  are screwed to the same plate, check they come out level and pack the sound board's standoffs with a washer if
  needed.
- **Amplifier socket and mounting holes** come from Adafruit's MAX9744 board file, so they should fit as drawn. Hold
  the amp over a 1:1 print once before soldering the socket.
- **12 V reaches the amp's VDD pin through the socket**, which bypasses its polarity protection. That's fine because
  the board's wiring is fixed, but don't also power the amp through its DC jack or terminal.
- **Module pin orders.** Check M2 and M1 against the modules you actually have.
- **LDD-350L footprint.** The same as the main board's: print at 1:1 and press a real LDD into the paper first.
- Mount both boards to one base plate using the corner holes, so the connector never takes strain.

## Routing

| Nets | Width |
|---|---|
| +12V_RAW, +12V (amplifier current, up to 5 A through the main board's F4), speaker outputs | 3.0 mm (net class Supply12V) |
| +12V_A2, LED_A2+, LED_A2− (aux 2 lamp), GND | 1.0 mm (net class Power); GND pours on both layers |
| I²S, microSD, I²C, +3V3_S | 0.3–0.5 mm |

- Route AGND as a short, direct trace from M2's GND pin to the amp's AGND pin, not through the ground pour.
- Keep the I²S lines (BCK, LCK, DIN) short and away from the 12 V amplifier path.
- Run F1's feed from J2's 12 V pins on its own track, not from the filtered side near C2.
- Keep the LED pair from U1 to J3 short and together, and off the GND pour.

## Files

- `araTrain_Sound.kicad_pro / .kicad_sch / .kicad_pcb`: the project
- `araTrain.kicad_sym`, `araTrain.pretty/`: the project's own symbols and footprints
- `BOM.csv`: bill of materials
- `board_silkscreen.png`: the silkscreen and pads as they print
- `assembled_preview.png`: both boards side by side
