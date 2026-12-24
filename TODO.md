# To do

## Next version

### Main board

1. Move the INA228 header (J8) above J5.

### Sound board

2. Add a DC-in screw terminal on the left edge, above J2, so the sound board can be powered on its own when it's
   cabled to the main board through J1 instead of plugged into J5. Placed there, the main board covers it when the
   boards are plugged together, so it can't be powered from both at once. Feed it into +12V_RAW (the same net as
   J2's 12 V pins, before L1), so the input filter and F1 still apply.
2a. Decouple the microSD card's supply: a 100 nF capacitor from M1 pin 2 (the breakout's 3V, its regulator
   output that feeds the card) to M1 pin 3 (GND), right beside M1. Pin 2 is unconnected today. Without it the
   card browned out during start-up (ACMD41 stopped answering after about 56 ms) and never mounted; a 100 nF
   fitted by hand across 3V and GND fixed it. Consider a 10 µF beside it as well.
2b. Let the DAC work without the amplifier: M2's GND only reaches ground through the MAX9744's AGND pin, so with
   no amp fitted the DAC has no ground and stays silent. Add a solder jumper (or 0 Ω link) from AGND to GND beside
   M2, closed when the amp isn't fitted and open when it is (to keep one ground point). Also print "back
   jumpers: 1L 2L 3H 4L" beside M2 on the silkscreen.

### Firmware, app and main board

3. Add support for PWM motor controllers, as well as the SyRen (packetized serial).
   - Give the second motor controller (J6, gate 2 of the 74AHCT125) its own Nano pin instead of sharing D8, so the
     two motors can be driven separately: needed for PWM controllers, which have no addressing. With SyRens the
     firmware sends address 129's packets on the new pin (or the same stream on both pins). Free pins today: D12,
     A1–A3 (D13 is the Nano's LED). The ESP32 can put a second UART's TX on any of them.
