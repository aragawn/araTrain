# araTrain controller carrier board (v2.3)

A 100 × 100 mm, two-layer, all through-hole carrier board for the araTrain main controller. It holds the Arduino
Nano ESP32, the 74AHCT125 level shifter, three Mean Well LDD-350L lamp drivers (front, rear and aux 1) with their DIM
transistors, and terminals for one or two SyRen 25s. It also has the INA228 header, two DS18B20 temperature probe
inputs, a wheel-sensor input, a general-purpose relay, and an edge connector for the sound board (which carries the
fourth lamp driver, aux 2).

Board corners are rounded to a 4 mm radius, concentric with the mounting holes (4 mm in from each edge). Use the same
radius, plus 0.3 to 0.5 mm clearance, for the inside corners of an enclosure.

## Status

**Routed and DRC clean in KiCad 10:** 0 violations, 0 unconnected pads and 0 footprint errors (see `DRC.rpt`).
Fabrication files are in `gerbers/`: copper, mask, paste, silkscreen and Edge.Cuts layers, plated and non-plated
drill files, and the job file (2 layers, 1.6 mm, 100 × 100 mm). Check them in your board maker's Gerber viewer
before ordering.

The schematic is written by a script and hasn't been through ERC. Run it if you change the schematic.

## Layout

- **Top edge:** J1 24V IN, F1 (24 V output fuse), J2 24V OUT and J3 12V IN, with the 12 V fuses F2 (wheel sensor),
  F3 (main board) and F4 (sound board) under them. The board title and a drawing of the app's loco sit right of J4.
- **Left edge, top to bottom:** J4 SYREN 1, J6 SYREN 2, J7 TEMP 1, J9 TEMP 2 and J10 WHEEL SENSOR. Each probe's
  resistors sit in an outline level with its terminal, and so do the wheel sensor's.
- **Middle:** three lamp-driver cells (AUX 1, REAR, FRONT), each with its fuse, LDD-350L, transistor, base resistor
  and pull-down. Under them, the relay driver (R18, R19, Q4) in one row, with K1 on the right.
- **Right:** the Nano (A1) with the level shifter (U4) below it, J8 INA228 on the edge with R8 under it, and J5
  (to the sound board) on the edge.
- **Bottom edge:** J11 E-STOP, J12 AUX 1, J13 REAR, J14 FRONT and J15 RELAY.

Silkscreen: terminal names outside each block and pin labels inside; resistor and capacitor numbers inside the part
with the value centred above; transistor numbers top left with the type reading up on the right; all text at least
0.8 mm.

## Opening it

1. Open `araTrain_Controller.kicad_pro` in KiCad 10 (the board file is in KiCad 10 format).
2. The project ships its own libraries (`araTrain.kicad_sym` and `araTrain.pretty`), registered in its
   `sym-lib-table` and `fp-lib-table`, so you don't need to install anything.
3. **Schematic:** every pin carries a net label, and matching labels join pins. There are no drawn wires. If ERC
   flags labels as "not connected to anything", that's cosmetic: each label sits right on its pin end.
4. **PCB:** GND zones on both layers. Press **B** to refill them after any change, then run
   *Inspect › Design Rules Checker*.
5. If you run *Tools › Update PCB from Schematic*, tick **Re-link footprints to schematic symbols based on their
   reference designators**: the generated schematic links to the board by reference, not by KiCad's internal IDs,
   so without it KiCad may try to replace or delete parts.

## What's on the board

| Ref | Part | Connects to |
|---|---|---|
| A1 | Arduino Nano ESP32 on 2 × 15 female headers | USB faces the top edge |
| U4 | SN74AHCT125N in a DIP-14 socket | D8 → gate 1 → SyRen 1 S1, and D8 → gate 2 → SyRen 2 S1; VCC from SyRen 1's 5V terminal |
| U1–U3 | Mean Well LDD-350L (pin style) | U1 aux 1, U2 rear, U3 front lamps; DIM pins switched by Q1–Q3 |
| F5–F7 | TR5 fuse, T500mA, in a Littelfuse 560-series socket (5.08 mm pitch) | One per LDD (F5 aux 1, F6 rear, F7 front), from +24V_IN to the driver's +Vin |
| Q1–Q3 | 2N3904 NPN (E-B-C, flat face to the front) | Q1 aux 1 (D4), Q2 rear (D3), Q3 front (D2) |
| R10–R12, R14–R16 | 4.7 k, 100 k | Base resistors and base pull-downs for Q1–Q3 |
| K1, Q4, R18, R19, D1 | G5V-2 12 V relay, 2N3904, 100 k, 1 k, 1N4148 | Relay driver on D7 (HIGH = relay on) |
| R5 | 10 k | D8 pull-up so the SyRen line idles high during boot |
| R17, C3 | 10 k, 1 nF | Wheel (hall) sensor pull-up and filter on D6 |
| R2, R6 | 4.7 k | 1-Wire pull-ups for TEMP 1 and TEMP 2 |
| R1, R4 / R3, R9 | 100 Ω, 1/4 W | Series protection in TEMP 1 / TEMP 2's 3V3 / DQ lines |
| R8 | 100 Ω, 1/4 W | Series protection in the INA228 header's (J8) 3V3 |
| R7, R13 | 4.7 k | I²C pull-ups (leave out if the INA228 breakout already has them, as Adafruit's does) |
| C1, C2 | 100 nF | C1: 74AHCT125 decoupling. C2: 12 V input decoupling by the Nano |
| F1 | 5 A mini blade (ATM) fuse in a Keystone 3568 holder | 24 V output (J2), fed from J1 |
| F2, F3, F4 | 1 A, 1 A, 5 A mini blade fuses in Keystone 3568 holders | From 12V IN: F2 wheel sensor, F3 main-board 12 V, F4 sound board (J5) |
| J1 | 24V IN | +24 V from the key isolator (before the contactor) through an off-board 7.5 A fuse, 16 AWG, and GND. Feeds the lamp fuses F5–F7 and F1 |
| J2 | 24V OUT | +24 V (through F1) and GND to the 24→12 V converter's input |
| J3 | 12V IN | From the 24→12 V converter. Splits into F2, F3 and F4 |
| J4 | SYREN 1 | S1, 0V, 5V terminals of the SyRen 25 |
| J6 | SYREN 2 (optional) | S1 and 0V of a second SyRen set to address 129. Don't connect its 5V terminal |
| J7, J9 | TEMP 1, TEMP 2 | DS18B20 probes: 3V3, GND, DQ. TEMP 1 on D9, TEMP 2 on D11 |
| J8 | INA228 | GND, 3V3 (through R8), SDA, SCL to the INA228 breakout over a short 4-wire cable |
| J10 | WHEEL SENSOR | A3144E: +12 V, GND, OUT |
| J11 | E-STOP | E-stop NC contact 2 to D10 (IN, GND) |
| J12, J13, J14 | AUX 1 / REAR / FRONT LEDS | Two 1 W LEDs in series per channel. **These loops float: never join them to GND** |
| J15 | RELAY | K1 contacts: COM, NC, NO. Isolated, 2 A at 30 V DC max |
| J5 | TO SOUND BOARD | Right-angle 8-way header into the sound board: GND, GND, 12V, 12V, SDA, GND, SCL, GND |

Pin mapping (firmware v1.4): D2 front, D3 rear, D4 aux 1, D6 wheel sensor, D7 relay, D8 SyRen, D9 / D11 TEMP 1 /
TEMP 2, D10 e-stop, A4 / A5 I²C. D5 is unused on this board: aux 2 is on the sound board, and the firmware sends its
level there over I²C. For a second SyRen set `SYREN2_FITTED = true` (and `SYREN2_REVERSED` if motor 2 faces the
other way). Each lamp transistor pulls DIM low when its GPIO is high, so the firmware inverts the PWM.

Prefer a MOSFET? A 2N7000 (S-G-D) uses the same footprint and pin order. Change R10–R12 to 100 Ω.

## Check before you order

- **Relay contacts: 2 A at 30 V DC maximum.** That suits signals, horns, small fans or a contactor coil, but not a
  motor or the 24 V traction supply. To switch something bigger, use this relay to drive a larger relay's coil.
- **LDD-350L footprint.** Taken from the datasheet's bottom-view drawing and mirrored for the top side. In top view,
  the top row reads 4 (−Vin), 3 (DIM), 1 (+Vin) left to right, and the bottom row reads 5 (−Vout), 6 (+Vout). Print
  the board at 1:1 and press a real LDD into the paper before ordering. The square pad is pin 1 (+Vin).
- **Nano ESP32.** Do the same 1:1 paper check for the header spacing (15.24 mm between rows).
- **Fuse holders (F1–F4).** The footprint is for the Keystone 3568 (or the coloured 3568-10/-15/-20). Other makers'
  mini blade holders often use a different hole layout, so check one against a 1:1 print first.
- **Fuse sockets (F5–F7).** The footprint is for Littelfuse 560-series TR5 sockets: 5.08 mm pitch, 1.0 mm holes,
  about 10 mm round. The 559 series looks the same but uses 7.18 mm pitch, so it won't fit. You can also solder a TR5
  fuse or a radial resettable fuse (PTC, 0.5 A hold, 30 V or more, 5.08 mm leads) straight in.
- **Screw terminals.** 5.0 mm pitch with 1.3 mm holes, which suits Phoenix MKDS / Degson style blocks. Check the
  hole size against the blocks you buy.

## Routing

Net classes (*File › Board Setup › Net Classes*):

| Class | Width | Nets | Priority |
|---|---|---|---|
| Supply24V | 3.0 mm | +24V_IN (J1 to F1 and F5–F7), +24V_OUT (F1 to J2): up to 5 A | 0 |
| Supply12V | 3.5 mm | +12V_IN (J3 to F2–F4), +12V_OUT (F4 to J5): up to 5 A | 1 |
| Power | 1.0 mm | the lamp feeds and loops (`+24V*`, `LED_*`), relay contacts, +12V after F3, GND | 2 |

The supply classes need priority over Power, because Power's `+24V*` pattern also matches the 24 V supply nets.

As routed: +24V_IN and +24V_OUT 3.0 mm; +12V_IN 3.5 mm; +12V_OUT 3.5 mm apart from one short 1.7 mm neck where it
passes a pad; +12V, lamp loops and relay contacts 1.0 mm; signals 0.3 mm. 336 segments and 13 vias.

- Keep at least 1 mm clearance between 24 V nets and 3.3 V logic.
- Keep each LED output pair (J12–J14 to the LDD pins 5 / 6) short and together, and off the GND pour. They float at
  up to about 21 V.
- Keep C1 close to U4's supply pins, and C2 near the Nano's VIN.
- The motor current never passes through this board. The shunt, contactor and SyRen power stay on heavy wiring
  off-board.

## Files

- `araTrain_Controller.kicad_pro / .kicad_sch / .kicad_pcb`: the project
- `araTrain.kicad_sym`, `araTrain.pretty/`: the project's own symbols and footprints
- `gerbers/`: fabrication files
- `DRC.rpt`: the latest DRC report
- `BOM.csv`: bill of materials
- `board_silkscreen.png`: the silkscreen and pads as they print
- `assembled_preview.png`: both boards side by side
