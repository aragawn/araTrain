# To do

## Next version

### Main board

1. Move the INA228 header (J8) above J5.

### Sound board

2. Add a DC-in screw terminal on the left edge, above J2, so the sound board can be powered on its own when it's
   cabled to the main board through J1 instead of plugged into J5. Placed there, the main board covers it when the
   boards are plugged together, so it can't be powered from both at once. Feed it into +12V_RAW (the same net as
   J2's 12 V pins, before L1), so the input filter and F1 still apply.
2a. Decouple the microSD card's supply, right beside M1:
   - 100 nF and 10 uF from M1 pin 2 (the breakout's 3V, its regulator output that feeds the card) to M1 pin 3
     (GND). Pin 2 is unconnected today. Without the 100 nF the card browned out during start-up (ACMD41 stopped
     answering after about 56 ms) and never mounted; a 100 nF fitted by hand across 3V and GND fixed it. The
     10 uF covers the larger current spikes when the card starts up and writes.
   - 10 uF from M1 pin 1 (the breakout's input, +3V3_S from the sound Nano) to GND. +3V3_S also feeds the DAC's
     VIN (M2 pin 6), so this steadies the DAC's supply too, for now, without separate capacitors at M2.
2b. Let the DAC work without the amplifier: M2's GND only reaches ground through the MAX9744's AGND pin, so with
   no amp fitted the DAC has no ground and stays silent. Add a solder jumper (or 0 Ω link) from AGND to GND beside
   M2, closed when the amp isn't fitted and open when it is (to keep one ground point). Also print "back
   jumpers: 1L 2L 3H 4L" beside M2 on the silkscreen.
2c. Carry the audio from the DAC to the amplifier on the board, instead of a 3.5 mm cable, through the module's
   second header. The purple GY-PCM5102A has a 9-pin row along its long edge (schematic and layout:
   github.com/Giuseppe499/KiCad-GY-PCM5102A, an open-source recreation of the module): FLT, DEMP, XSMT, FMT,
   A3V3, G, R, G, L, at 2.54 mm. With the module fitted as on the board (6-pin header on the right, SCK at the
   bottom), the row runs along the module's bottom edge, 0.84 mm below SCK, with FLT 6.46 mm left of SCK and L
   26.78 mm left of it (SCK to L measured 26.4 mm on a real module, a close match). In M2's footprint
   coordinates (SCK = pad 1 at 0,0), the row's pins sit at y = +0.84, x = -6.46, -9.00, -11.54, -14.08,
   -16.62, -19.16, -21.70, -24.24, -26.78. Add a 1x9 female socket there (the module gets a 9-pin header
   soldered pointing down, like its main header), and wire:
   - L (pin 9) to M3 pin 2 (LIN), R (pin 7) to M3 pin 1 (RIN): short, side by side, away from the I2S lines and
     the 12 V input. RIN and LIN are on the amp's socket but unconnected today.
   - G (pins 6 and 8) to AGND, with M2's existing AGND track to the amp.
   - XSMT (pin 3): see 2d. FLT, DEMP, FMT and A3V3 left unconnected (set by the back jumpers).
   The L and R pins carry the same signal as the jack (470 ohm and 2.2 uF on the module), fine for the amp.
   Check against 2b: G on the board may give the DAC its ground that way. Before ordering, print the footprint
   1:1 and lay the module on it. As with any board edit, all tracks and vias are taken off for rerouting.
2d. Put the DAC's soft mute under firmware control. Today XSMT is tied high on the module by back jumper 3H, so
   the DAC is always un-muted, and any start-up or reset glitch reaches the speaker (a squeak once needed a reset
   to clear). Leave jumper 3 fully open (its middle pad is XSMT, H ties it to 3.3 V, L to ground) and wire XSMT,
   pin 3 of the 9-pin row from 2c, to a free sound Nano pin: D4 (Nano pin 24), beside D2 (AMP_SHDN) and D3.
   Other free pins: D8, D9, A2, A3, A6, A7. Add a 10 kohm pull-down on it, so the DAC stays muted while the Nano
   boots or is unplugged. The silkscreen note from 2b then reads "back jumpers: 1L 2L 3 open 4L".
   Firmware: hold XSMT low at start-up until I2S is running and the card's sounds are loaded, then raise it
   (the PCM5102A ramps the volume up and down itself); drop it again before a reset, while the card is reloaded,
   and when nothing has played for a while. Report it in the serial status line.

### Firmware, app and main board

3. Add support for PWM motor controllers, as well as the SyRen (packetized serial).
   - Give the second motor controller (J6, gate 2 of the 74AHCT125) its own Nano pin instead of sharing D8, so the
     two motors can be driven separately: needed for PWM controllers, which have no addressing. With SyRens the
     firmware sends address 129's packets on the new pin (or the same stream on both pins). Free pins today: D12,
     A1–A3 (D13 is the Nano's LED). The ESP32 can put a second UART's TX on any of them.
