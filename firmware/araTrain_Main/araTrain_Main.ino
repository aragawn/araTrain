/*
  araTrain Main Controller - firmware v3.1 (7.25" gauge ride-on, SyRen 25)
  -------------------------------------------------------------------------
  Arduino Nano ESP32. Handles everything that moves or must be safe:
    - Bluetooth Low Energy link to the phone app
    - traction motor through a Dimension Engineering SyRen 25 (packetized serial),
      plus an OPTIONAL second SyRen 25 for a second motor (address 129, same
      signal line). Set SYREN2_FITTED below.
    - momentum, speed limit, hold-to-brake, controlled STOP
    - up to 4 lamp circuits (front, rear, aux 1, aux 2), each a Mean Well
      LDD-350L constant-current driver. A transistor or MOSFET module shorts the
      driver's DIM pin, so the Nano controls on/off and brightness with 500 Hz
      PWM: dim/bright switch and smooth fades. Unused channels can be left empty.
      From carrier board v2.3, aux 2 lives on the sound board (v1.4): its level is
      sent over I2C (command 08), and the sound Nano does the PWM and the fade.
      D5 still carries aux 2's PWM too, for v2.2 carrier boards.
    - battery monitor: INA228 on I2C (address 0x40) with a 50 A / 75 mV shunt.
      Volts, amps, watts and state of charge. State of charge counts amp-hours
      with a Peukert correction for heavy loads, is saved in flash so it survives
      switching off, and is re-checked against resting voltage after 8+ hours of
      rest (the app sends the phone's clock, since the board has none).
      Low-battery speed limit from the voltage.
    - ground speed and odometer from an A3144E hall-effect switch on D6, with
      magnets on an axle (8 per turn, 5" wheel by default; both set in the app since v2.7). Speed is timed
      between pulses, so it stays steady at a crawl. Wheel size can be
      set in the app as a wheel diameter and magnet count.
    - a general-purpose relay (carrier board K1, 2 A at 30 V DC), switched from
      the app. It keeps its state if the phone disconnects and is off at power-up.
    - two OPTIONAL DS18B20 temperature probes (e.g. motor and battery), each on
      its own 1-Wire bus (D9 and A3, 4.7k pull-ups on the carrier board). Each
      has a warning limit set from the app; above it the speed is capped at
      TEMP_HOT_MAX % until it cools by TEMP_HYST degrees. A missing probe is
      simply reported as missing.
    - failsafes: phone disconnect, missing keep-alive, or wired e-stop -> stop
      (v2.1: fixed a false keep-alive stop when a command arrived as the clock ticked; timeout 2 s)
      (v1.9: the e-stop input is debounced, 30 ms, so motor noise can't stop the train; v2.0: 100 ms, and the
      app is told each time the input opens, for how long, and whether it stopped the train)
    - the electronics are powered from BEFORE the contactor, so this board stays
      awake when the e-stop drops traction power. It holds the throttle at zero
      and re-initialises the SyRen (autobaud) when traction power returns.
    - settings kept in flash (v1.5): speed limit, momentum, lamp brightness, dimmed
      brightness (v2.0: for each LED driver), volume, temperature limits and whether SyRen 2 is fitted are saved
      when the app changes them and used from power-up, before any phone connects.
      The app's own settings (board build, buttons, probe labels, units) are kept
      here too, so a new phone picks them up. All of it survives firmware updates.
    - Bluetooth name and PIN set from the app (v1.5). With a PIN, the phone must pair
      (enter the PIN once) before it can connect. To clear a forgotten name or PIN,
      open the Serial Monitor at 115200 baud and send:  reset ble
      v1.9: the pairing is bonded (stored on the board), so a phone pairs once, not after every power-up.
    - v3.1: OPTIONAL Wi-Fi access point with a WiThrottle server, so a WiThrottle handset (WiTcontroller, Engine Driver)
      can drive the loco with no command station or router. Switched on, named and given a password in the app
      (Settings > Bluetooth and wireless). See "Wi-Fi access point and WiThrottle server" below. To switch Wi-Fi off and
      clear its name and password over USB, send:  reset wifi
    - OPTIONAL sound module on I2C (address 0x42). If it is missing, unplugged
      or hangs, driving is unaffected: all I2C traffic runs in its own task.

  THIS IS A SOFTWARE STOP ONLY. A ride-on locomotive also needs a hardware
  e-stop that removes power independently of this code, a main fuse and
  mechanical brakes. Test every failsafe with the wheels off the ground first.

  Board:      Arduino Nano ESP32. Tools > Pin Numbering > "By GPIO number (legacy)".
  Libraries:  OneWireNg (Piotr Stolarz) and DallasTemperature (Miles Burton), from the
              Library Manager. Not Paul Stoffregen's OneWire: on the Nano ESP32 it can't find
              a probe on D11 (GPIO38), so remove it if it's installed. OneWireNg stands in for
              it, so the sketch still includes <OneWire.h>. Everything else is in the ESP32 core.
  SyRen DIP:  packetized serial, address 128 (Dimension Engineering DIP wizard).
              Second SyRen (optional): address 129. Both S1 inputs get the same
              packets; each SyRen only obeys its own address.
  License:    MIT

  BLE protocol (text written to the COMMAND characteristic):
    T<n>    throttle, -100..100 (sign = direction)        T45, T-30
            T+0 / T-0: stopped, with forward / reverse selected (v1.8)
    X       STOP: controlled stop over STOP_SECONDS
    B<b>    brake on (1) / off (0)
    M<n>    momentum 0..10
    Y<n>    speed limit 10..100 %
    L<i><b> lamp i (0 front, 1 rear, 2 aux 1, 3 aux 2) on/off   L11, L21
    D<b>    dim the lamps (1) / full brightness (0)
    P<n>    lamp brightness 5..100 %, every LED driver
    U<n>    dimmed brightness 5..100 %, every LED driver
    v<12|24> battery voltage; h<n> battery amp-hours 1..250 (v2.2)
    S<n>=1 / S<n>=0  hold a sound (loops while S<n>=1 keeps coming, at least every 1.5 s), let go (v2.4)
    r<1|0>  reverse the battery current reading, if the shunt is wired the other way (v2.3)
    P<d>=<n> / U<d>=<n>   the same for LED driver d (0..3) alone (v2.0)
    A<b>    follow direction on (1) / off (0)
    A<b><f><r> the same, and which LED drivers (0-3) it uses: f lights going forward, r in reverse,
            both switched by f's L command. Saved. A101 = on, drivers 1 and 2 (the default)   (v1.7)
    E<b>    engine sound on/off              -> sound module
    S<n>    play sound clip n (2 horn, 4 coupler, 9..32 your own) -> sound module
    G<b>    bell ringing on/off              -> sound module
    V<n>    volume 0..30                     -> sound module
    b<n>    bass -12..+12 dB (v2.5, saved)   -> sound module (sound firmware v0.14)
    d<n>    wheel diameter in hundredths of an inch, 200..1600 (v2.7, saved)
    m<n>    magnets per turn of the sensed axle, 1..32 (v2.7, saved)
    e<i><b> LED driver i (0-3) is a Mars light (1) / plain (0), saved (v3.0)  e01, e00
            While on, a Mars light sweeps: a full flash and a weaker one each second, never fully dark.
    w<c>=<p> volume of one sound, 0..100 % (v2.5, saved; up to 200 % since v2.6) -> sound module (sound firmware v0.14; v0.18 for over 100 %)
            c: 1 engine, 2 horn, 3 bell, 4 coupler, 5 brakes, 6 engine start, 7 engine stop, 8 brake release
    R       reset the gauge to 100% (after a full charge)
    Z<n>    phone's clock, Unix seconds (sent on connect, used to measure rest time)
    O       reset the trip distance
    J1<b>   relay on (1) / off (0)                             J11, J10
    H<i><n> temperature warning limit for probe i (1 or 2), deg C, 0 = off   H190, H250
    I<b>    SyRen 2 fitted (1) / not fitted (0), saved                 (v1.5)
    F<i><b> LED driver i (0-3) flashes while on (1) / steady (0)       (v1.6)  F01, F00
    N<name> Bluetooth name, 1..20 letters, digits, space, - or _, saved (v1.5)
    C<pin>  Bluetooth PIN, 6 digits; C alone removes the PIN, saved       (v1.5)
            N and C restart the board to apply them, but only while it is stopped;
            otherwise they apply at the next power-up.
    W<b>    Wi-Fi access point and WiThrottle server on (1) / off (0), saved (v3.1)
    Q<name> Wi-Fi network name, 1..32 characters (no " or \); Q alone = use the Bluetooth name, saved (v3.1)
    q<pass> Wi-Fi password (WPA2), 8..63 characters (no " or \), saved (v3.1). Send Q and q with a write WITH response:
            they can be longer than one BLE packet. The network restarts to use a new name or password.
    K       keep-alive (app sends every 500 ms)
  CONFIG characteristic (v1.5), read / write, up to 512 bytes:
    read:   {"fw":"3.1","s":<sound firmware, 14 = v0.14, 0 = none (v2.6)>,"n":"<name>","p":<1 if a PIN is set>,"c":<app settings JSON, or 0>,
             "w":<Wi-Fi on>,"ws":"<Wi-Fi network name>","wk":<1 if a Wi-Fi password is set>,"wu":<1 if the network is up>,"wt":<1 if a handset is connected>}
            (v3.1; the Wi-Fi fields are left out if they would push the reply past 512 bytes. The password is never sent back.)
    write:  the app's settings JSON (up to 440 bytes). Stored as-is; the board doesn't read it.
  STATUS notifies 17 bytes, little-endian (fits one BLE packet):
    [0] format 1   [1] speed % (int8)   [2] target (int8)   [3] warning bits
    [4-5] battery centivolts (0xFFFF unknown)   [6-7] battery deciamps, + = discharge (0x7FFF unknown)
    [8-9] watts (int16)   [10-11] amp-hours used x100, load-corrected (0xFFFF unknown)
    [12] battery capacity Ah   [13] state of charge % (0xFF unknown)   [14] bit 0: checked against resting voltage, bit 1: relay on
    [15-16] ground speed, mm/s
  ODOMETER notifies 13 bytes every second, on the same characteristic:
    [0] format 2   [1-4] total metres (uint32)   [5-8] trip metres (uint32)
    [9-10] always 10000 (was the wheel calibration before v2.8)   [11] magnets per turn
    [12] always 0 (was the calibration state before v2.8)
  TEMPERATURE notifies 8 bytes every second, on the same characteristic:
    [0] format 3   [1-2] probe 1, deci-degrees C (int16, 0x7FFF = no probe)   [3-4] probe 2
    [5] probe 1 limit, deg C (0 = off)   [6] probe 2 limit   [7] bit 0/1: probe 1/2 found, bit 2/3: probe 1/2 over its limit
    warning bits: 1 low battery, 2 e-stop open, 4 no sound module, 8 stopping,
                  16 no battery monitor, 32 state of charge at or below 50%,
                  64 probe 1 over its limit, 128 probe 2 over its limit
*/

// Tools > Pin Numbering must be "By GPIO number (legacy)". With the default "By Arduino pin" setting, the I2C pins
// A4 / A5 are handed to some libraries as GPIO 18 / 19, and GPIO 19 is the Nano's USB line: the board drops off USB
// as soon as it starts. Stop the build instead.
#if defined(BOARD_HAS_PIN_REMAP) && !defined(BOARD_USES_HW_GPIO_NUMBERS)
#error "Set Tools > Pin Numbering > By GPIO number (legacy), then compile again."
#endif

#include "esp_rom_gpio.h"   // v3.0: SyRen stream copied to a second pin
#include "soc/gpio_sig_map.h"
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>
#include <BLESecurity.h>
#include <esp_gap_ble_api.h>
#include <Wire.h>
#include <Preferences.h>
#include <WiFi.h>          // v3.1: Wi-Fi access point for WiThrottle handsets
#include <ESPmDNS.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#if __has_include("esp_arduino_version.h")
#include "esp_arduino_version.h"
#endif
#ifndef ESP_ARDUINO_VERSION_MAJOR
#define ESP_ARDUINO_VERSION_MAJOR 2
#endif

// ---------------- Pins ----------------
const int PIN_SYREN_TX = D8;                   // -> 74AHCT125 -> SyRen S1 (10k pull-up on D8)
const int PIN_DCC_A = A6, PIN_DCC_B = A7;      // v3.0: DCC out (board v3.0 J17, through the 74AHCT125); held low until DCC is supported
const int PIN_SYREN2_TX = D12;                 // v3.0: carrier board v3.0 gives SyRen 2 its own line (10k pull-up on D12).
                                               // The same serial stream goes out on both pins (address 129 picks SyRen 2);
                                               // D12 is unconnected on older boards, where both SyRens share D8
const int PIN_SYREN_RX_UNUSED = D5;            // nothing is received from the SyRen; D5 is unused on this board. Naming it
                                               // stops newer cores using their default RX pin, which can be one of ours
const int NUM_LAMPS    = 4;
const int PIN_LAMP[NUM_LAMPS] = { D2, D3, D4, D5 };   // front, rear, aux 1, aux 2 -> switch -> LDD-350L DIM pin
// The switch shorts DIM to -Vin when its input is HIGH, which turns the driver OFF.
// So these outputs are inverted: 100% duty = lamp dark, 0% duty = full brightness.
const int PIN_ESTOP    = D10;                  // NC e-stop contact to GND. Open = stop.
const int PIN_VBAT     = A0;                   // optional fallback: 100k / 10k divider (not fitted with the INA228)
const int PIN_SDA      = A4;                   // I2C to the sound module
const int PIN_SCL      = A5;
const int PIN_HALL     = D6;                   // A3144E output (10k pull-up to 3.3 V; sensor powered from 12 V)
const int NUM_RELAYS   = 1;
const int PIN_RELAY[NUM_RELAYS] = { D7 };      // HIGH = relay on (2N3904 driver on the carrier board)
const int NUM_TEMPS    = 2;
const int PIN_TEMP[NUM_TEMPS] = { D9, A3 };     // DS18B20 data (DQ), one probe per bus, 4.7k pull-up to 3.3 V.
                                                // v3.0: TEMP 2 on A3 (carrier board v3.0). It was D11 = GPIO38, where the
                                                // OneWire library can't find a probe; on a v2.x board use D11 here, with OneWireNg

// ---------------- Settings ----------------
// Start-up log: true waits up to 8 s for the Serial Monitor, then prints each start-up step, so a crash shows where it
// happened. Leave false for normal running (the loco starts straight away).
const bool    BOOT_DEBUG     = false;
const char*   DEVICE_NAME    = "araTrain-725";  // default name; set your own from the app (Settings > Bluetooth)
const uint8_t SYREN_ADDR     = 128;
const bool    SYREN2_FITTED  = false;  // default only: the app's Board build page sets this (saved in flash)
const uint8_t SYREN2_ADDR    = 129;    // its DIP switches: packetized serial, address 129
const bool    SYREN2_REVERSED = false; // true if motor 2 faces the other way (or swap its M1/M2 wires)
const uint8_t SOUND_ADDR     = 0x42;             // must match the sound module
const float   STOP_SECONDS   = 2.0;    // full speed -> 0 on STOP or a failsafe
const float   BRAKE_SECONDS  = 3.0;    // full speed -> 0 while brake is held
const unsigned long KEEPALIVE_TIMEOUT = 2000;   // ms without commands -> stop (v2.1: 2 s; the app now sends every 250 ms)
const bool    USE_ESTOP_INPUT = true;  // bench testing without the button: jumper D10 to GND
const unsigned long ESTOP_DEBOUNCE_MS = 100; // the contact must read open this long (v1.9: 30 ms, v2.0: 100 ms), so noise or a jolt can't trip it
const bool    RGB_SWAP_GREEN_BLUE = false; // a few early Nano ESP32 boards have the RGB LED's green and blue swapped
// v2.2: the battery (12 V or 24 V, and its amp-hours) is set in the app's Settings and kept on the board.
// These are the defaults. Low battery, "freshly charged" and resting voltages scale with the number of 12 V blocks.
const int     BATT_VOLTS_DEFAULT = 24;   // 2 x 12 V AGM in series
const float   VBAT_LOW_PER_12V   = 11.5; // under load, per 12 V block
const uint8_t INA_ADDR       = 0x40;   // INA228, A0 and A1 to GND
const float   SHUNT_OHMS     = 0.0015; // 50 A / 75 mV shunt = 1.5 milliohm
const float   MAX_AMPS       = 50.0;   // sets the INA228's current resolution
const float   BATTERY_AH_DEFAULT = 70.0; // 2 x 12 V 70 Ah in series = 70 Ah at 24 V
const float   AUTO_RESET_FULL_PER_12V = 12.8; // at switch-on, a resting battery at or above this (per 12 V block) resets the gauge (0 = off)
volatile int   battVolts = BATT_VOLTS_DEFAULT;   // 12 or 24
volatile float battAh    = BATTERY_AH_DEFAULT;   // 1..250
volatile bool  inaInvert = false;   // v2.3: shunt or INA228 sense leads the other way round: flip current and charge
inline int battBlocks() { return battVolts >= 24 ? 2 : 1; }
const float   PEUKERT        = 1.10;   // typical AGM; 1.00 turns the heavy-load correction off
const float   CHARGE_EFF     = 0.90;   // share of regenerated amp-hours credited back (lead-acid is not 100% efficient)
const uint32_t REST_SECONDS  = 8UL * 3600;   // rest needed before resting voltage is trusted
// Resting voltage of ONE 12 V AGM at 100%, 90% ... 10% (Fullriver table, 80 F, 8 h rest). Use your battery's own table if it has one.
const float   OCV_TABLE[10]  = { 12.83, 12.72, 12.60, 12.47, 12.34, 12.20, 12.06, 11.91, 11.76, 11.61 };
const bool    USE_A0_FALLBACK = false; // true only if the A0 divider is fitted
const float   VBAT_DIVIDER   = 11.0;   // fallback divider (100k + 10k) / 10k
const float   VBAT_CAL       = 1.00;   // fallback divider calibration
const float   CURRENT_LSB    = MAX_AMPS / 524288.0;   // INA228: max current / 2^19
// v2.7: wheel diameter and magnets per turn are settings (app: Settings > Wheel sensor), saved in flash
float   wheelDiaIn = 5.0;              // rolling diameter of the wheel on the sensed axle, inches
int     magnets    = 8;                // magnets per turn of that axle
uint32_t hallDebounceUs = 750;         // ignore pulses closer than this; set from the two above (about 150 mph, at most 1 ms)
void wheelSetupChanged();
const uint32_t HALL_TIMEOUT_US  = 1500000;// no pulse for 1.5 s = stopped
const int     LOW_BATT_MAX   = 30;     // max speed % when battery is low
const int     TEMP_LIMIT_DEFAULT[2] = { 90, 50 };   // deg C, until the app sends its own (probe 1 motor, probe 2 battery)
const int     TEMP_HYST      = 3;      // a hot probe must cool this far below its limit to clear
const int     TEMP_HOT_MAX   = 50;     // max speed % while a probe is over its limit

// ---------------- BLE UUIDs (same values are in the app) ----------------
#define SERVICE_UUID "6e7a0001-5c2b-4f1a-9d3e-0b7a1c2d3e4f"
#define CMD_UUID     "6e7a0002-5c2b-4f1a-9d3e-0b7a1c2d3e4f"
#define STATUS_UUID  "6e7a0003-5c2b-4f1a-9d3e-0b7a1c2d3e4f"
#define CONFIG_UUID  "6e7a0004-5c2b-4f1a-9d3e-0b7a1c2d3e4f"   // v1.5: settings, name, PIN state

// ---------------- Sound module I2C protocol (see araTrain_Sound.ino) ----------------
// Each command is 3 bytes: [cmd, a, b]. Several may be sent in one transaction.
enum : uint8_t { SND_ENGINE = 0x01, SND_SPEED = 0x02, SND_PLAY = 0x03, SND_LOOP = 0x04,
                 SND_VOLUME = 0x05, SND_STOP_ALL = 0x06, SND_BRAKE = 0x07, SND_LAMP = 0x08,
                 SND_HUSH = 0x09, SND_BASS = 0x0A, SND_CLIPVOL = 0x0B };   // v2.5: bass (dB + 12, 0..24); one sound's volume (clip, 0..100 %)   // v2.4: stop a clip now (sound firmware v0.13; older ones ignore it)
const uint8_t CLIP_BELL = 3;
// v2.4: a sound held down in the app (the horn): S<n>=1 starts it looping and must be repeated while held;
// S<n>=0, or no repeat for HOLD_TIMEOUT, stops it
const unsigned long HOLD_TIMEOUT = 1500;
uint8_t       holdClip = 0;
unsigned long holdUntil = 0;
void sound(uint8_t c, uint8_t a, uint8_t b);
void holdStop() {
  if (!holdClip) return;
  sound(SND_LOOP, holdClip, 0);        // older sound firmware: finish the current pass
  sound(SND_HUSH, holdClip, 0);        // v0.13 and later: trail off now, over about half a second
  holdClip = 0;
}
struct SndMsg { uint8_t c, a, b; };

// ---------------- State ----------------
BLECharacteristic* statusChar = nullptr;
QueueHandle_t cmdQueue, sndQueue;
volatile bool connected = false;
volatile bool justDisconnected = false;
volatile bool soundOk = false;

int   targetSpeed = 0;      // -100..100 from the throttle
float currentSpeed = 0;     // -100..100 actually sent to the SyRen
int   lastDir = 1;
int   momentum = 3;
int   maxSpeed = 60;
bool  braking = false, stopping = false, estop = false, lowBatt = false;
bool  linkFault = false;            // phone link lost while moving; cleared by the next command
// v2.0 diagnostics, sent to the app as packet type 4: why the board last stopped the train, and every time the
// e-stop input read open (how long, and whether that was long enough to stop the train)
uint8_t  diagCause = 0, diagCount = 0;   // cause: 1 e-stop input opened, 2 keep-alive lost
uint16_t diagOpenMs = 0;
bool     diagTripped = false, diagPending = false;
unsigned long cmdFlashAt = 0;       // when the last command (other than keep-alive) arrived
bool  syrenReady = false;          // SyRen has had its autobaud byte since it last powered up
unsigned long syrenInitAt = 2000;  // when to send it (ms); pushed back while traction power is off
bool  lights[NUM_LAMPS] = { true, false, false, false };
bool  flashing[NUM_LAMPS] = { false, false, false, false };   // v1.6: flash while on, 1 Hz (0.5 s on, 0.5 s off)
bool  marsLamp[NUM_LAMPS] = { false, false, false, false };   // v3.0: Mars light pattern while on (saved)
bool  lampsDimmed = false;
bool  relayOn[NUM_RELAYS] = { false };
int   brightPct[NUM_LAMPS] = {100, 100, 100, 100}, dimPct[NUM_LAMPS] = {25, 25, 25, 25};   // v2.0: each LED driver has its own
float lampLevel[NUM_LAMPS] = { 0, 0, 0, 0 };         // current brightness 0..1, fades toward its target
bool  autoHeadlights = true;
int   autoFront = 0, autoRear = 1;     // v1.7: which LED drivers follow direction (set from the app, saved)
bool  engineOn = false, bellOn = false;
int   volume = 20;
int   bassDb = 0;                              // v2.5: bass boost/cut in dB, -12..+12 (the sound board's filter)
const int NUM_CLIPVOL = 8;                     // v2.5: a volume for each of sounds 1..8, 0..100 %
int   clipVol[NUM_CLIPVOL + 1] = { 0, 100, 100, 100, 100, 100, 100, 100, 100 };
int   lastSentSpeed = -1;
int   lastSentAux2 = -1;
volatile uint8_t soundFw = 0;                  // v2.6: the sound board's firmware (14 = v0.14), 0 = no sound board
volatile bool cfgRepublish = false;            // v2.6: CONFIG needs rewriting (the sound board came or went)                       // aux 2 brightness last sent to the sound board (-1 = resend)
float vbat = 0;
volatile bool  inaOk = false;          // battery monitor answering
volatile float inaV = 0, inaA = 0;     // volts, amps (+ = discharge)
volatile float ahUsed = 0;             // amp-hours used since the last reset (saved in flash)
volatile bool  ahKnown = false;
volatile bool  battChangeReq = false;  // v2.8: the battery voltage setting changed: work the gauge out again
volatile bool  inaResetReq = false;
volatile float socPct = -1;            // state of charge, -1 = unknown
volatile bool  socRested = false;      // checked against resting voltage this session
volatile uint32_t phoneUnix = 0;       // phone clock at phoneUnixMs (0 = not received)
volatile unsigned long phoneUnixMs = 0;

// Wheel sensor (hall pulses counted in an interrupt)
portMUX_TYPE hallMux = portMUX_INITIALIZER_UNLOCKED;
volatile uint32_t hallCount = 0, hallLastUs = 0, hallPeriodUs = 0;
volatile float odoMetres = 0, tripMetres = 0;
volatile bool  tripResetReq = false;
float    groundIps = 0;                // ground speed, inches per second
unsigned long lastOdoMsg = 0;
// Created in setup(), not as globals: OneWire sets its pin up in its constructor, and on newer ESP32 cores touching a
// pin before the Arduino core has started can crash the board before setup() even runs.
OneWire* owBus[NUM_TEMPS] = { nullptr, nullptr };
DallasTemperature* tempSens[NUM_TEMPS] = { nullptr, nullptr };
bool  tempFound[NUM_TEMPS] = { false, false };
float tempC[NUM_TEMPS] = { NAN, NAN };
int   tempLimit[NUM_TEMPS] = { TEMP_LIMIT_DEFAULT[0], TEMP_LIMIT_DEFAULT[1] };
bool  tempHot[NUM_TEMPS] = { false, false };
unsigned long lastTempRead = 0, lastTempMsg = 0, tempRescanAt = 0;

// ---------------- Start-up log (BOOT_DEBUG) ----------------
const char* resetName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON: return "power on";      case ESP_RST_SW: return "software restart";
    case ESP_RST_PANIC: return "CRASH (panic)";   case ESP_RST_INT_WDT: return "CRASH (interrupt watchdog)";
    case ESP_RST_TASK_WDT: return "CRASH (task watchdog)"; case ESP_RST_WDT: return "CRASH (watchdog)";
    case ESP_RST_BROWNOUT: return "BROWNOUT (supply dipped)"; case ESP_RST_EXT: return "reset pin";
    default: return "other";
  }
}
void bootLog(const char* step) {
  if (!BOOT_DEBUG) return;
  Serial.printf("[boot %6lu ms] %s\n", millis(), step); Serial.flush(); delay(30);
}

// ---------------- Settings kept in flash (v1.5) ----------------
// Namespace "settings" (the battery and odometer counts use "aratrain"). Saved 2 s after the last change, so dragging
// a slider costs one write, not dozens.
Preferences setPrefs;
BLECharacteristic* configChar = nullptr;
bool  syren2Fitted = SYREN2_FITTED;
String bleName, appCfg;                // Bluetooth name; the app's settings JSON (stored as-is)
uint32_t blePin = 0;                   // the 6-digit PIN (stored in flash as pin + 1, so 0 means none and 000000 works)
bool  pinSet = false;
bool  setDirty = false;
unsigned long setDirtyAt = 0, restartAt = 0;
volatile bool cfgWritten = false;      // the app wrote new settings (BLE task); saved from loop()
char  cfgIncoming[441];                // fixed buffer: no memory allocation inside the critical section
size_t cfgIncomingLen = 0;
portMUX_TYPE cfgMux = portMUX_INITIALIZER_UNLOCKED;

// v3.1 Wi-Fi settings and state (declared here, before settingsLoad() and configPublish() use them)
bool     wifiOn = false, wifiUp = false, wtConnected = false;
String   wifiSsid, wifiPass;               // empty SSID = use the Bluetooth name; the password needs 8..63 characters

void settingsLoad() {
  setPrefs.begin("settings", false);
  maxSpeed     = constrain(setPrefs.getInt("ymax", maxSpeed), 10, 100);
  momentum     = constrain(setPrefs.getInt("mom", momentum), 0, 10);
  int b0 = constrain(setPrefs.getInt("bright", 100), 5, 100), d0 = constrain(setPrefs.getInt("dim", 25), 5, 100);   // before v2.0: one for all
  for (int i = 0; i < NUM_LAMPS; i++) {
    char k[8];
    snprintf(k, sizeof k, "bright%d", i); brightPct[i] = constrain(setPrefs.getInt(k, b0), 5, 100);
    snprintf(k, sizeof k, "dim%d", i);    dimPct[i]    = constrain(setPrefs.getInt(k, d0), 5, 100);
    snprintf(k, sizeof k, "mars%d", i);   marsLamp[i]  = setPrefs.getBool(k, false);
  }
  volume       = constrain(setPrefs.getInt("vol", volume), 0, 30);
  bassDb       = constrain(setPrefs.getInt("bass", 0), -12, 12);
  wheelDiaIn   = constrain(setPrefs.getFloat("wdia", 5.0f), 2.0f, 16.0f);   // v2.7
  magnets      = constrain(setPrefs.getInt("mag", 8), 1, 32);
  wheelSetupChanged();
  for (int i = 1; i <= NUM_CLIPVOL; i++) { char k[8]; snprintf(k, sizeof k, "cv%d", i); clipVol[i] = constrain(setPrefs.getInt(k, 100), 0, 200); }
  tempLimit[0] = constrain(setPrefs.getInt("tlim1", tempLimit[0]), 0, 150);
  tempLimit[1] = constrain(setPrefs.getInt("tlim2", tempLimit[1]), 0, 150);
  syren2Fitted = setPrefs.getBool("syren2", SYREN2_FITTED);
  battVolts    = setPrefs.getInt("bv", BATT_VOLTS_DEFAULT) == 12 ? 12 : 24;
  battAh       = constrain(setPrefs.getFloat("bah", BATTERY_AH_DEFAULT), 1.0f, 250.0f);
  inaInvert    = setPrefs.getBool("inainv", false);
  int af = setPrefs.getInt("autof", 0), ar = setPrefs.getInt("autor", 1);
  if (af >= 0 && af < NUM_LAMPS && ar >= 0 && ar < NUM_LAMPS && af != ar) { autoFront = af; autoRear = ar; }
  bleName      = setPrefs.getString("name", DEVICE_NAME);
  uint32_t p   = setPrefs.getUInt("pin", 0);
  pinSet       = p != 0;
  blePin       = pinSet ? p - 1 : 0;
  appCfg       = setPrefs.getString("cfg", "");
  wifiOn       = setPrefs.getBool("wifi", false);        // v3.1
  wifiSsid     = setPrefs.getString("ssid", "");
  wifiPass     = setPrefs.getString("wpa", "");
  if (bleName.length() == 0) bleName = DEVICE_NAME;
}

void settingsChanged() { setDirty = true; setDirtyAt = millis(); }

void settingsSave() {
  setPrefs.putInt("ymax", maxSpeed);  setPrefs.putInt("mom", momentum);
  for (int i = 0; i < NUM_LAMPS; i++) {
    char k[8];
    snprintf(k, sizeof k, "bright%d", i); setPrefs.putInt(k, brightPct[i]);
    snprintf(k, sizeof k, "dim%d", i);    setPrefs.putInt(k, dimPct[i]);
    snprintf(k, sizeof k, "mars%d", i);   setPrefs.putBool(k, marsLamp[i]);
  }
  setPrefs.putInt("vol", volume); setPrefs.putInt("bass", bassDb);
  setPrefs.putFloat("wdia", wheelDiaIn); setPrefs.putInt("mag", magnets);
  for (int i = 1; i <= NUM_CLIPVOL; i++) { char k[8]; snprintf(k, sizeof k, "cv%d", i); setPrefs.putInt(k, clipVol[i]); }
  setPrefs.putInt("tlim1", tempLimit[0]); setPrefs.putInt("tlim2", tempLimit[1]);
  setPrefs.putBool("syren2", syren2Fitted);
  setPrefs.putInt("bv", battVolts); setPrefs.putFloat("bah", battAh); setPrefs.putBool("inainv", inaInvert);
  setPrefs.putInt("autof", autoFront); setPrefs.putInt("autor", autoRear);   // Preferences skips the write when a value hasn't changed
  setDirty = false;
}

// What the app reads from the CONFIG characteristic
String wifiName();
void configPublish() {
  if (!configChar) return;
  String w = ",\"w\":" + String(wifiOn ? 1 : 0) + ",\"ws\":\"" + wifiName() + "\",\"wk\":" + String(wifiPass.length() >= 8 ? 1 : 0) +
             ",\"wu\":" + String(wifiUp ? 1 : 0) + ",\"wt\":" + String(wtConnected ? 1 : 0);   // v3.1: Wi-Fi (never the password)
  String j = "{\"fw\":\"3.1\",\"s\":" + String(soundFw) + ",\"n\":\"" + bleName + "\",\"p\":" + String(pinSet ? 1 : 0) +
             ",\"c\":" + (appCfg.length() ? appCfg : String("0"));
  j += (j.length() + w.length() < 511 ? w : String("")) + "}";
  configChar->setValue((uint8_t*)j.c_str(), j.length());
}

bool nameOk(const String& n) {
  if (n.length() < 1 || n.length() > 20) return false;
  for (size_t i = 0; i < n.length(); i++) { char ch = n[i]; if (!(isalnum(ch) || ch == ' ' || ch == '-' || ch == '_')) return false; }
  return true;
}

// Name or PIN changed: restart to apply, but never while the loco is moving or being driven
void requestRestart() { if (targetSpeed == 0 && fabs(currentSpeed) < 0.5) restartAt = millis() + 800; }

void clearBonds() {                    // a new PIN means every phone has to pair again
  int n = esp_ble_get_bond_device_num();
  if (n <= 0) return;
  esp_ble_bond_dev_t* list = (esp_ble_bond_dev_t*)malloc(sizeof(esp_ble_bond_dev_t) * n);
  if (!list) return;
  esp_ble_get_bond_device_list(&n, list);
  for (int i = 0; i < n; i++) esp_ble_remove_bond_device(list[i].bd_addr);
  free(list);
}

// Start (or restart) one probe: non-blocking conversions, 11-bit (0.125 C, 375 ms)
void tempStart(int i) {
  if (!owBus[i]) { owBus[i] = new OneWire(PIN_TEMP[i]); tempSens[i] = new DallasTemperature(owBus[i]); }
  tempSens[i]->begin();
  tempFound[i] = tempSens[i]->getDeviceCount() > 0;
  if (tempFound[i]) {
    tempSens[i]->setResolution(11);
    tempSens[i]->setWaitForConversion(false);
    tempSens[i]->requestTemperatures();
  }
}

// Once a second: read each probe's last conversion and start the next. Probes can be plugged in later.
void tempUpdate(unsigned long now) {
  if (now - lastTempRead < 1000) return;
  lastTempRead = now;
  bool rescan = (long)(now - tempRescanAt) >= 0;
  if (rescan) tempRescanAt = now + 5000;
  for (int i = 0; i < NUM_TEMPS; i++) {
    if (!tempFound[i]) {
      tempC[i] = NAN; tempHot[i] = false;
      if (rescan) tempStart(i);
      continue;
    }
    float t = tempSens[i]->getTempCByIndex(0);
    if (t == DEVICE_DISCONNECTED_C || t < -55 || t > 125) { tempFound[i] = false; tempC[i] = NAN; tempHot[i] = false; continue; }
    tempC[i] = t;
    if (tempLimit[i] <= 0) tempHot[i] = false;
    else if (t >= tempLimit[i]) tempHot[i] = true;
    else if (t < tempLimit[i] - TEMP_HYST) tempHot[i] = false;
    tempSens[i]->requestTemperatures();
  }
}

float nominalInchesPerPulse() { return PI * wheelDiaIn / magnets; }
float inchesPerPulse() { return nominalInchesPerPulse(); }   // v2.8: no calibration factor; set the wheel diameter instead
void  wheelSetupChanged() {            // v2.7: new wheel size or magnet count sets the shortest gap between pulses
  // v2.9: was 60 mph with a 5 ms ceiling, which could throw away every pulse while the wheel turned fast (a big
  // wheel setting, or a drill on the bench) so speed read 0 until it slowed. Now 150 mph, and never over 1 ms:
  // the Hall switch's output is clean, so this only has to stop a glitch counting twice
  hallDebounceUs = (uint32_t)constrain(nominalInchesPerPulse() / 2640.0f * 1e6f, 100.0f, 1000.0f);
}

void IRAM_ATTR hallISR() {
  uint32_t t = micros();
  portENTER_CRITICAL_ISR(&hallMux);
  uint32_t dt = t - hallLastUs;
  if (hallCount == 0 || dt >= hallDebounceUs) {
    hallPeriodUs = hallCount ? dt : 0;
    hallLastUs = t;
    hallCount++;
  }
  portEXIT_CRITICAL_ISR(&hallMux);
}
unsigned long lastCmd = 0, lastStep = 0, lastStatus = 0, lowSince = 0, lastSpeedMsg = 0;

// ---------------- SyRen packetized serial ----------------
// Packet: address, command, value (0..127), checksum = (address + command + value) & 0x7F
void syrenSend(uint8_t addr, uint8_t cmd, uint8_t val) {
  uint8_t pkt[4] = { addr, cmd, val, (uint8_t)((addr + cmd + val) & 0x7F) };
  Serial1.write(pkt, 4);
}

void syrenDrive(float speedPct) {        // -100..100
  int p = (int)round(fabs(speedPct) * 127.0 / 100.0);
  if (p > 127) p = 127;
  bool fwd = speedPct >= 0;
  syrenSend(SYREN_ADDR, fwd ? 0 : 1, p);   // command 0 = forward, 1 = backward
  if (syren2Fitted) {                       // 4 ms per packet at 9600 baud: both fit easily in 50 ms
    bool fwd2 = SYREN2_REVERSED ? !fwd : fwd;
    syrenSend(SYREN2_ADDR, fwd2 ? 0 : 1, p);
  }
}

// ---------------- Outputs ----------------
// ---------------- Lamp PWM (works on ESP32 core 2.x and 3.x) ----------------
const uint32_t LAMP_PWM_HZ = 500;      // LDD-L DIM input accepts 100 Hz - 1 kHz
const uint8_t  LAMP_PWM_BITS = 10;     // duty 0..1023

void lampPwmSetup() {
  for (int i = 0; i < NUM_LAMPS; i++) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
    ledcAttach(PIN_LAMP[i], LAMP_PWM_HZ, LAMP_PWM_BITS);
#else
    ledcSetup(i, LAMP_PWM_HZ, LAMP_PWM_BITS);
    ledcAttachPin(PIN_LAMP[i], i);
#endif
  }
}

void lampWrite(int i, float level) {   // level 0..1 = perceived brightness
  float lin = powf(level, 2.2f);       // gamma: equal slider steps look like equal brightness steps
  uint32_t off = (uint32_t)round((1.0f - lin) * 1023);   // inverted: HIGH = DIM shorted = dark
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PIN_LAMP[i], off);
#else
  ledcWrite(i, off);
#endif
}

void sound(uint8_t c, uint8_t a, uint8_t b);   // defined below, with the sound-module code

// v3.0: Mars light. The real lamp swings its beam in a figure eight, so a watcher sees a bright flash as it
// sweeps past, then a weaker one on the return, about once a second, and the lamp never goes fully dark.
const uint32_t MARS_PERIOD_MS = 1000;
float marsShape(uint32_t ms) {         // 0.12..1 of the lamp's set brightness
  float p = (ms % MARS_PERIOD_MS) / (float)MARS_PERIOD_MS * 2.0f * (float)M_PI;
  float a = cosf(p), b = -a;
  a = a > 0 ? a * a * a : 0;           // main flash
  b = b > 0 ? 0.45f * b * b * b : 0;   // return flash, under half as bright
  return 0.12f + 0.88f * (a + b);
}

void applyLights() {                   // called every 50 ms
  bool on[NUM_LAMPS];
  for (int i = 0; i < NUM_LAMPS; i++) on[i] = lights[i];
  if (autoHeadlights) {                // headlight switch follows direction of travel (aux lamps are always manual)
    on[autoFront] = lights[autoFront] && lastDir > 0;
    on[autoRear]  = lights[autoFront] && lastDir < 0;
  }
  bool flashPhase = (millis() / 500) % 2 == 0;
  for (int i = 0; i < NUM_LAMPS; i++) if (flashing[i] && on[i]) on[i] = flashPhase;
  float target[NUM_LAMPS];
  for (int i = 0; i < NUM_LAMPS; i++) target[i] = (lampsDimmed ? dimPct[i] : brightPct[i]) / 100.0f;
  for (int i = 0; i < NUM_LAMPS; i++) {
    float t = on[i] ? target[i] : 0;
    float step = flashing[i] ? 1.0f : 0.1f;   // fade: full change in about half a second; a flashing lamp switches at once
    lampLevel[i] += constrain(t - lampLevel[i], -step, step);
    // a Mars light fades in and out as usual and sweeps while it is lit (D5, aux 2 on v2.2 boards, too;
    // on the sound board the sound Nano makes aux 2's sweep itself, so its level below stays steady)
    lampWrite(i, marsLamp[i] ? lampLevel[i] * marsShape(millis()) : lampLevel[i]);
  }
  // aux 2 on the sound board: send its target brightness when it changes; the sound Nano fades to it
  int aux2 = on[3] ? (int)round(target[3] * 100) : 0;
  if (aux2 != lastSentAux2) { sound(SND_LAMP, 0, (uint8_t)aux2); lastSentAux2 = aux2; }
}

// ---------------- Sound module (optional) ----------------
void sound(uint8_t c, uint8_t a = 0, uint8_t b = 0) {
  if (!sndQueue) return;                 // not created yet (very early in setup): sending to it would crash
  SndMsg m = { c, a, b };
  xQueueSend(sndQueue, &m, 0);           // never blocks the control loop
}

void soundResendState() {
  sound(SND_VOLUME, volume);
  sound(SND_BASS, (uint8_t)(bassDb + 12));
  for (int i = 1; i <= NUM_CLIPVOL; i++) sound(SND_CLIPVOL, i, clipVol[i]);
  sound(SND_ENGINE, engineOn);
  sound(SND_LOOP, CLIP_BELL, bellOn);
  lastSentSpeed = -1;
  lastSentAux2 = -1;                     // applyLights() sends aux 2's level again
  sound(SND_LAMP, 1, marsLamp[3]);       // v3.0: aux 2 Mars light (sound firmware v0.20+; older ones ignore it)
}

// ---------------- INA228 battery monitor (called only from the I2C task) ----------------
bool inaWrite16(uint8_t reg, uint16_t v) {
  Wire.beginTransmission(INA_ADDR);
  Wire.write(reg); Wire.write((uint8_t)(v >> 8)); Wire.write((uint8_t)(v & 0xFF));
  return Wire.endTransmission() == 0;
}

bool inaRead(uint8_t reg, uint8_t n, uint8_t* out) {
  Wire.beginTransmission(INA_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;     // repeated start
  if (Wire.requestFrom((int)INA_ADDR, (int)n) != n) return false;
  for (int i = 0; i < n; i++) out[i] = Wire.read();
  return true;
}

bool inaInit() {
  uint8_t id[2];
  if (!inaRead(0x3E, 2, id) || id[0] != 0x54 || id[1] != 0x49) return false;   // "TI"
  inaWrite16(0x00, 0x8000);            // CONFIG: reset
  delay(3);
  inaWrite16(0x00, 0x0000);            // CONFIG: ADCRANGE 0 = +/-163.84 mV shunt range
  inaWrite16(0x01, 0xFB6A);            // ADC_CONFIG: continuous V+I+T, 1052 us each, 16x average
  uint16_t cal = (uint16_t)round(13107.2e6 * CURRENT_LSB * SHUNT_OHMS);   // 1875 for 1.5 mohm / 50 A
  return inaWrite16(0x02, cal);        // SHUNT_CAL
}

// Reads volts, amps and charge. chargeAh returns the INA228's own count since its last reset.
bool inaPoll(float& volts, float& amps, float& chargeAh) {
  uint8_t b[5];
  if (!inaRead(0x05, 3, b)) return false;                       // VBUS: 20 bits in 23..4
  volts = (((uint32_t)b[0] << 16 | (uint32_t)b[1] << 8 | b[2]) >> 4) * 195.3125e-6;
  if (!inaRead(0x07, 3, b)) return false;                       // CURRENT: signed 20 bits
  int32_t ci = (int32_t)((uint32_t)b[0] << 24 | (uint32_t)b[1] << 16 | (uint32_t)b[2] << 8) >> 12;
  amps = ci * CURRENT_LSB;
  if (!inaRead(0x0A, 5, b)) return false;                       // CHARGE: signed 40 bits, coulombs
  int64_t q = (int64_t)((uint64_t)b[0] << 56 | (uint64_t)b[1] << 48 | (uint64_t)b[2] << 40 |
                        (uint64_t)b[3] << 32 | (uint64_t)b[4] << 24) >> 24;
  chargeAh = q * CURRENT_LSB / 3600.0;
  return true;
}

// State of charge (%) from the resting voltage of one 12 V battery, by interpolating OCV_TABLE.
float socFromRestingVolts(float v12) {
  if (v12 >= OCV_TABLE[0]) return 100;
  for (int i = 0; i < 9; i++)
    if (v12 >= OCV_TABLE[i + 1])
      return 100 - 10 * i - 10 * (OCV_TABLE[i] - v12) / (OCV_TABLE[i] - OCV_TABLE[i + 1]);
  float s = 10 - 10 * (OCV_TABLE[9] - v12) / (OCV_TABLE[8] - OCV_TABLE[9]);   // below 10%: extend the last step
  return s < 0 ? 0 : s;
}

// Runs as its own FreeRTOS task: a slow or missing module can't stall driving.
// Owns the I2C bus: sound module (optional) and INA228 battery monitor (optional).
void soundTask(void*) {
  bootLog("I2C task: Wire");
  Wire.begin(PIN_SDA, PIN_SCL, 100000);  // 100 kHz: more tolerant of cable noise
  Wire.setTimeOut(20);
  bootLog("I2C task: battery and distance from flash");
  unsigned long lastProbe = 0, lastIna = 0, lastInaProbe = 0;

  Preferences prefs;                     // state of charge survives switching off
  prefs.begin("aratrain", false);
  float effAh = prefs.getFloat("ah", 0); // load-corrected amp-hours used, saved
  float lastSaved = effAh, qPrev = 0, drawnSinceBoot = 0;
  uint32_t savedOff = prefs.getUInt("off", 0);   // phone clock when last running (0 = unknown)
  unsigned long lastPoll = 0, lastTimeSave = 0;
  bool firstReading = true, restChecked = false, staleCleared = false;
  ahUsed = effAh; ahKnown = true;
  socPct = constrain(100.0f * (1 - effAh / battAh), 0.0f, 100.0f);

  float odoM = prefs.getFloat("odo", 0), tripM = prefs.getFloat("trip", 0), lastOdoSave = odoM;
  prefs.remove("cal");                  // v2.8: a calibration saved by older firmware no longer applies
  odoMetres = odoM; tripMetres = tripM;
  uint32_t lastHallCount = hallCount;

  for (;;) {
    // ----- odometer: runs at least 10 times a second -----
    uint32_t hc = hallCount, dp = hc - lastHallCount;
    lastHallCount = hc;
    if (dp) { float d = dp * inchesPerPulse() * 0.0254; odoM += d; tripM += d; }
    if (tripResetReq) { tripResetReq = false; tripM = 0; prefs.putFloat("trip", 0); }
    if (odoM - lastOdoSave >= 25) {      // save every 25 m (about 65 writes per mile)
      prefs.putFloat("odo", odoM); prefs.putFloat("trip", tripM); lastOdoSave = odoM;
    }
    odoMetres = odoM; tripMetres = tripM;

    SndMsg m;
    if (xQueueReceive(sndQueue, &m, pdMS_TO_TICKS(100)) == pdTRUE) {
      uint8_t buf[24]; int n = 0;
      do { buf[n++] = m.c; buf[n++] = m.a; buf[n++] = m.b; }
      while (n < 24 && xQueueReceive(sndQueue, &m, 0) == pdTRUE);
      if (soundOk) {
        Wire.beginTransmission(SOUND_ADDR);
        Wire.write(buf, n);
        if (Wire.endTransmission() != 0) soundOk = false;
      }
    }
    if (millis() - lastProbe > 2000) {     // is the module there?
      lastProbe = millis();
      bool ok = false;
      uint8_t fw = 0;
      if (Wire.requestFrom((int)SOUND_ADDR, 4) == 4) {
        uint8_t magic = Wire.read();
        fw = Wire.read();
        while (Wire.available()) Wire.read();
        ok = (magic == 0xA5);
      }
      if (ok && !soundOk) { soundOk = true; soundResendState(); Serial.printf("Sound module found (firmware v0.%u)\n", fw); }
      if (!ok && soundOk) { soundOk = false; Serial.println("Sound module lost"); }
      uint8_t nowFw = ok ? fw : 0;                         // v2.6: tell the app which sound firmware is fitted
      if (nowFw != soundFw) { soundFw = nowFw; cfgRepublish = true; }
    }

    // ----- battery monitor -----
    if (!inaOk && millis() - lastInaProbe > 2000) {
      lastInaProbe = millis();
      if (inaInit()) {                     // the INA228's own count starts again from 0
        qPrev = 0; lastPoll = millis();
        inaOk = true; Serial.println("INA228 battery monitor found");
      }
    }
    if (inaOk && millis() - lastIna >= 250) {
      lastIna = millis();
      float v, a, q;
      if (inaPoll(v, a, q)) {
        static bool invWas = false;
        bool inv = inaInvert;
        if (inv) { a = -a; q = -q; }       // v2.3: + must mean drawn from the battery
        if (inv != invWas) { invWas = inv; qPrev = q; }   // the setting just changed: don't count a jump
        inaV = v; inaA = a;
        float dt = (millis() - lastPoll) / 1000.0; lastPoll = millis();
        float dq = q - qPrev; qPrev = q;   // amp-hours since the last reading (+ = discharge)
        if (dq > 0) {
          float amps = dt > 0 ? dq * 3600 / dt : 0;
          const float I20 = battAh / 20.0;  // the 20-hour rate the capacity is quoted at
          float k = (PEUKERT > 1 && amps > I20) ? powf(amps / I20, PEUKERT - 1) : 1;   // heavy loads cost more
          effAh += dq * k;
          drawnSinceBoot += dq;
        } else {
          effAh += dq * CHARGE_EFF;        // regenerative braking puts some back
        }

        if (firstReading) {                // freshly charged battery at switch-on: start at 100%
          firstReading = false;
          if (AUTO_RESET_FULL_PER_12V > 0 && v >= AUTO_RESET_FULL_PER_12V * battBlocks() && fabs(a) < 2.0 && effAh > 0.5) {
            inaResetReq = true; Serial.println("Battery looks fully charged - gauge reset");
          }
        }
        if (inaResetReq) { inaResetReq = false; effAh = 0; }
        if (battChangeReq) {               // v2.8: new battery voltage: estimate again from the voltage if near rest, else start full
          battChangeReq = false;
          effAh = fabs(a) < 1.0 ? battAh * (1 - socFromRestingVolts(v / battBlocks()) / 100) : 0;
          socRested = false;
          Serial.printf("Battery set to %d V - gauge worked out again\n", (int)battVolts);
        }

        // Rest check: once the phone has sent its clock, see how long the loco was off.
        uint32_t pu = phoneUnix;
        if (pu && !restChecked) {
          restChecked = true;
          uint32_t now = pu + (millis() - phoneUnixMs) / 1000;
          if (savedOff && now > savedOff && now - savedOff >= REST_SECONDS && fabs(a) < 1.0 && drawnSinceBoot < 0.2) {
            float s = socFromRestingVolts(v / battBlocks());   // per 12 V block
            effAh = battAh * (1 - s / 100);
            socRested = true;
            Serial.printf("Rested %lu h: resting voltage %.2f V -> %.0f%%\n", (unsigned long)((now - savedOff) / 3600), v, s);
          }
        }
        if (pu && millis() - lastTimeSave > 60000) {      // remember when we were last running
          lastTimeSave = millis();
          prefs.putUInt("off", pu + (millis() - phoneUnixMs) / 1000);
        }
        if (!pu && !staleCleared && drawnSinceBoot > 0.2) {  // driven without a clock: old timestamp is no longer valid
          staleCleared = true; prefs.putUInt("off", 0); savedOff = 0;
        }

        if (effAh < 0) effAh = 0;
        if (effAh > battAh * 1.2) effAh = battAh * 1.2;
        ahUsed = effAh;
        socPct = constrain(100.0f * (1 - effAh / battAh), 0.0f, 100.0f);
        if (fabs(effAh - lastSaved) >= 0.1 || (effAh == 0 && lastSaved != 0)) {
          prefs.putFloat("ah", effAh); lastSaved = effAh;  // about 700 writes per full discharge
        }
      } else {
        inaOk = false; Serial.println("INA228 battery monitor lost");
      }
    } else if (!inaOk && inaResetReq) {    // reset requested with no monitor: clear the saved figure
      inaResetReq = false; effAh = 0; ahUsed = 0; socPct = 100;
      prefs.putFloat("ah", 0); lastSaved = 0;
    }
  }
}

// ---------------- Commands ----------------
unsigned long cmdGapMax = 0;            // v2.0: longest wait between phone commands since the last serial heartbeat
// ---------------- v3.1: Wi-Fi access point and WiThrottle server ----------------
// With Wi-Fi on (Settings > Bluetooth and wireless in the app), the board starts its own Wi-Fi network (WPA2, 192.168.4.1)
// and a WiThrottle server on port 12090, advertised over mDNS as "_withrottle._tcp". A WiThrottle handset (WiTcontroller,
// Engine Driver, ...) joins the network and finds the server by itself. One handset at a time; it drives this loco at
// whatever address it asks for. Speed, direction and functions go through the same ramp, limits and e-stop as the app.
// Whichever controller sent the last throttle command drives; each has its own failsafe:
//   phone:    Bluetooth disconnect or no keep-alive for KEEPALIVE_TIMEOUT
//   handset:  TCP disconnect, or nothing received for WT_TIMEOUT (it is told to send a heartbeat every WT_HEARTBEAT_S)
// Functions: F0 headlights, F1 bell, F2 horn (held), F3 engine sound, F4 dim lamps, F5 rear lamp, F6 aux 1, F7 aux 2,
//            F8 relay, F9 coupler sound, F10 follow direction (the headlight switch lights the front or rear lamp
//            for the direction of travel, as the app's Follow direction setting)
const uint16_t WT_PORT = 12090;
const int      WT_HEARTBEAT_S = 4;
const unsigned long WT_TIMEOUT = 5000;
const int      WT_NUM_FN = 11;
const char*    WT_FN_LABEL[WT_NUM_FN] = { "Headlights", "Bell", "Horn", "Engine sound", "Dim lamps", "Rear lamp",
                                          "Aux 1", "Aux 2", "Relay", "Coupler", "Follow direction" };
uint8_t  ctlSrc = 0;                       // who drives: 0 the phone app, 1 the WiThrottle handset
WiFiServer wtServer(WT_PORT);
WiFiClient wtClient;
bool     wtHave = false, wtHorn = false;
String   wtLine, wtKey = "S3";             // the address the handset acquired, as it wrote it ("S3", "L1234")
char     wtThr = 'T';                      // the handset's throttle letter (T, S, 0-5)
int      wtSpeed = 0, wtDir = 1;           // 0..126, 1 forward / 0 reverse
unsigned long wtLastMsg = 0;

bool wifiTextOk(const String& s, size_t lo, size_t hi) {
  if (s.length() < lo || s.length() > hi) return false;
  for (size_t i = 0; i < s.length(); i++) { char ch = s[i]; if (ch < 0x20 || ch > 0x7E || ch == '"' || ch == '\\') return false; }
  return true;
}
String wifiName() { return wifiSsid.length() ? wifiSsid : bleName; }

void wtSend(const String& s) { if (wtConnected) { wtClient.print(s); wtClient.print('\n'); } }
String wtPre() { return String("M") + wtThr + "A" + wtKey + "<;>"; }
bool wtFn(int f) {                          // current state of function f
  switch (f) {
    case 0: return lights[autoFront];
    case 1: return bellOn;
    case 2: return wtHorn;
    case 3: return engineOn;
    case 4: return lampsDimmed;
    case 5: return lights[autoRear];
    case 6: return lights[2];
    case 7: return lights[3];
    case 8: return relayOn[0];
    case 10: return autoHeadlights;
    default: return false;
  }
}
void wtSendFn(int f) { wtSend(wtPre() + "F" + (wtFn(f) ? "1" : "0") + String(f)); }
void wtHornOff() { if (wtHorn) { wtHorn = false; if (holdClip == 2) holdStop(); } }

void wtSetFn(int f, bool on) {               // switch function f on or off
  switch (f) {
    case 0: lights[autoFront] = on; break;
    case 1: bellOn = on; sound(SND_LOOP, CLIP_BELL, bellOn); break;
    case 2: if (on) { wtHorn = true; if (holdClip != 2) { holdStop(); holdClip = 2; sound(SND_LOOP, 2, 1); } holdUntil = millis() + HOLD_TIMEOUT; }
            else wtHornOff();
            break;
    case 3: engineOn = on; sound(SND_ENGINE, engineOn); break;
    case 4: lampsDimmed = on; break;
    case 5: lights[autoRear] = on; break;
    case 6: lights[2] = on; break;
    case 7: lights[3] = on; break;
    case 8: relayOn[0] = on; digitalWrite(PIN_RELAY[0], on ? HIGH : LOW); break;
    case 9: if (on) sound(SND_PLAY, 4); break;
    case 10: autoHeadlights = on; break;      // not saved: the app sends its own setting when it connects
  }
}

void wtStop(bool fault) {                    // the handset drove, and it's gone or asked to stop
  if (ctlSrc != 1) return;
  if (fault && (targetSpeed != 0 || fabs(currentSpeed) > 0.5)) linkFault = true;
  targetSpeed = 0; stopping = true; wtSpeed = 0;
}

void wtDrive() {                             // speed and direction from the handset -> the throttle
  ctlSrc = 1; linkFault = false; cmdFlashAt = millis();
  int pct = (wtSpeed * 100 + 63) / 126;
  targetSpeed = constrain(wtDir ? pct : -pct, -100, 100);
  lastDir = wtDir ? 1 : -1;
  stopping = false;
}

void wtAcquired() {                          // tell the handset the loco is its, with labels and current states
  wtSend(String("M") + wtThr + "+" + wtKey + "<;>");
  String lab = String("M") + wtThr + "L" + wtKey + "<;>";
  for (int f = 0; f < WT_NUM_FN; f++) lab += String("]\\[") + WT_FN_LABEL[f];
  wtSend(lab);
  for (int f = 0; f < WT_NUM_FN; f++) wtSendFn(f);
  wtSend(wtPre() + "V" + String(wtSpeed));
  wtSend(wtPre() + "R" + String(wtDir));
  wtSend(wtPre() + "s1");                    // 128 speed steps
}

void wtHandle(String ln) {
  wtLastMsg = millis();
  if (ln == "Q") { wtStop(false); wtClient.stop(); return; }
  if (ln[0] == '*') return;                  // heartbeat, or heartbeat on / off
  if (ln[0] == 'N') { wtSend("*" + String(WT_HEARTBEAT_S)); return; }   // the handset's name: repeat the heartbeat period
  if (ln.startsWith("PPA")) { if (ln[3] == '0') wtStop(false); wtSend("PPA1"); return; }
  if (ln[0] != 'M' || ln.length() < 3) return;
  char thr = ln[1], act = ln[2];
  int sep = ln.indexOf("<;>");
  String key = sep > 3 ? ln.substring(3, sep) : String("*");
  String cmd = sep >= 0 ? ln.substring(sep + 3) : String("");
  if (act == '+') {                          // acquire: this board is whatever loco the handset asked for
    wtThr = thr; wtKey = key; wtHave = true; wtAcquired(); return;
  }
  if (!wtHave || thr != wtThr) return;
  if (act == '-') { wtStop(false); wtHornOff(); wtHave = false; wtSend(String("M") + wtThr + "-" + wtKey + "<;>"); return; }
  if (act != 'A' || cmd.length() == 0) return;
  switch (cmd[0]) {
    case 'V': { int v = cmd.substring(1).toInt();
                if (v < 0) wtStop(false);                              // V-1: emergency stop
                else { wtSpeed = constrain(v, 0, 126); wtDrive(); } } break;
    case 'R': wtDir = cmd[1] == '0' ? 0 : 1; if (ctlSrc == 1 || wtSpeed) wtDrive(); wtSend(wtPre() + "R" + String(wtDir)); break;
    case 'X': wtStop(false); wtSend(wtPre() + "V0"); break;              // emergency stop: controlled stop, as the app's STOP
    case 'I': wtSpeed = 0; wtDrive(); break;                           // idle
    case 'F': case 'f': {                    // F1n pressed / F0n released; f1n / f0n sets it
                int fn = cmd.substring(2).toInt(); bool down = cmd[1] == '1';
                if (fn < 0 || fn >= WT_NUM_FN) break;
                if (cmd[0] == 'f') wtSetFn(fn, down);
                else if (fn == 2) wtSetFn(2, down);                    // the horn sounds while held
                else if (down) wtSetFn(fn, !wtFn(fn));                 // the others latch: each press toggles
                wtSendFn(fn);
              } break;
    case 'q': if (cmd[1] == 'V') wtSend(wtPre() + "V" + String(wtSpeed)); else if (cmd[1] == 'R') wtSend(wtPre() + "R" + String(wtDir)); break;
  }
}

void wtDisconnect() {
  wtStop(true); wtHornOff();
  wtConnected = false; wtHave = false; wtLine = "";
  wtClient.stop();
  Serial.println("WiThrottle handset disconnected");
}

void wifiApply() {                           // start, stop or restart the access point to match the settings
  if (wtConnected) wtDisconnect();
  if (wifiUp) { MDNS.end(); wtServer.end(); WiFi.softAPdisconnect(true); WiFi.mode(WIFI_OFF); wifiUp = false; }
  if (!wifiOn) { Serial.println("Wi-Fi off"); return; }
  if (wifiPass.length() < 8) { Serial.println("Wi-Fi not started: set a password of 8 to 63 characters in the app"); return; }
  WiFi.mode(WIFI_AP);
  String ss = wifiName();
  if (!WiFi.softAP(ss.c_str(), wifiPass.c_str())) { Serial.println("Wi-Fi access point failed to start"); WiFi.mode(WIFI_OFF); return; }
  wtServer.begin(); wtServer.setNoDelay(true);
  if (MDNS.begin("aratrain")) { MDNS.addService("withrottle", "tcp", WT_PORT); }
  wifiUp = true;
  Serial.printf("Wi-Fi network %s up at %s, WiThrottle on port %u\n", ss.c_str(), WiFi.softAPIP().toString().c_str(), WT_PORT);
}

void wtLoop(unsigned long now) {
  if (!wifiUp) return;
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  WiFiClient in = wtServer.accept();
#else
  WiFiClient in = wtServer.available();
#endif
  if (in) {
    if (wtConnected && wtClient.connected()) { in.print("HMaraTrain: another throttle is already connected\n"); in.stop(); }
    else {
      wtClient = in; wtClient.setNoDelay(true); wtConnected = true; wtHave = false; wtLine = ""; wtLastMsg = now;
      wtSend("VN2.0");
      wtSend("RL1]\\[" + bleName + "}|{3}|{S");
      wtSend("PPA1");
      wtSend("*" + String(WT_HEARTBEAT_S));
      Serial.println("WiThrottle handset connected");
    }
  }
  if (!wtConnected) return;
  if (!wtClient.connected()) { wtDisconnect(); return; }
  while (wtClient.available()) {
    char ch = wtClient.read();
    if (ch == '\n' || ch == '\r') { if (wtLine.length()) wtHandle(wtLine); wtLine = ""; if (!wtConnected) return; }
    else if (wtLine.length() < 120) wtLine += ch;
  }
  if (wtHorn) holdUntil = now + HOLD_TIMEOUT;            // the horn keeps sounding while the handset holds F2
  // nothing at all from the handset (not even a heartbeat) while it drives: stop. It stays connected, and drives again
  // with its next speed command
  if (ctlSrc == 1 && targetSpeed != 0 && (long)(now - wtLastMsg) > (long)WT_TIMEOUT) {
    Serial.printf("No WiThrottle heartbeat for %lu ms - stopping\n", now - wtLastMsg);
    diagCause = 2; diagPending = true;
    wtStop(true); wtSend(wtPre() + "V0");
  }
}

void handleCommand(const char* c) {
  { unsigned long t = millis(); if (connected && lastCmd && t - lastCmd > cmdGapMax) cmdGapMax = t - lastCmd; lastCmd = t; }
  linkFault = false;
  if (c[0] != 'K') cmdFlashAt = lastCmd;
  int n = atoi(c + 1);
  switch (c[0]) {
    case 'T': ctlSrc = 0;                              // v3.1: the phone drives
              targetSpeed = constrain(n, -100, 100);
              if (n != 0) lastDir = n > 0 ? 1 : -1;
              else if (c[1] == '-') lastDir = -1;      // v1.8: T-0 / T+0 = stopped, direction set (Follow direction lamps swap)
              else if (c[1] == '+') lastDir = 1;
              stopping = false;
              break;
    case 'v': { int bv = (n == 12) ? 12 : 24;                                       // v2.2: battery 12 or 24 V
                // v2.8: a corrected setting clears the battery alarms: the low-battery limit, and a gauge
                // worked out with the wrong voltage
                if (bv != battVolts) { battVolts = bv; lowBatt = false; lowSince = 0; battChangeReq = true; settingsChanged(); } } break;
    case 'h': battAh = constrain((float)n, 1.0f, 250.0f); settingsChanged(); break;   // v2.2: battery amp-hours
    case 'r': inaInvert = (n == 1); settingsChanged(); break;                       // v2.3: reverse the current reading
    case 'X': targetSpeed = 0; stopping = true; Serial.println("STOP (X) from the app"); break;   // stops whoever drives
    case 'B': braking = (n == 1); sound(SND_BRAKE, braking); break;
    case 'M': momentum = constrain(n, 0, 10); settingsChanged(); break;
    case 'Y': maxSpeed = constrain(n, 10, 100); settingsChanged(); break;
    case 'L': { int i = c[1] - '0'; if (i >= 0 && i < NUM_LAMPS) lights[i] = (c[2] == '1'); } break;
    case 'F': { int i = c[1] - '0'; if (i >= 0 && i < NUM_LAMPS) flashing[i] = (c[2] == '1'); } break;
    case 'e': { int i = c[1] - '0';                                   // v3.0: Mars light
                if (i >= 0 && i < NUM_LAMPS && marsLamp[i] != (c[2] == '1')) {
                  marsLamp[i] = (c[2] == '1'); settingsChanged();
                  if (i == 3) sound(SND_LAMP, 1, marsLamp[3]);
                } } break;
    case 'D': lampsDimmed = (n == 1); break;
    case 'P': case 'U': {               // P<pct> / U<pct>: every LED driver; v2.0: P<driver>=<pct> / U<driver>=<pct>: one driver
                int* lv = c[0] == 'P' ? brightPct : dimPct;
                if (c[1] >= '0' && c[1] <= '9' && c[2] == '=') { int i = c[1] - '0'; if (i < NUM_LAMPS) lv[i] = constrain(atoi(c + 3), 5, 100); }
                else for (int i = 0; i < NUM_LAMPS; i++) lv[i] = constrain(n, 5, 100);
                settingsChanged();
              } break;
    case 'A': autoHeadlights = (c[1] == '1');
              if (strlen(c) >= 4) {
                int f = c[2] - '0', r = c[3] - '0';
                if (f >= 0 && f < NUM_LAMPS && r >= 0 && r < NUM_LAMPS && f != r && (f != autoFront || r != autoRear)) {
                  autoFront = f; autoRear = r; settingsChanged();
                }
              }
              break;
    case 'E': engineOn = (n == 1); sound(SND_ENGINE, engineOn); break;
    case 'S': {
                const char* eq = strchr(c, '=');
                if (!eq) { if (n >= 1 && n <= 32) sound(SND_PLAY, n); break; }   // S<n>: play once
                if (n < 1 || n > 32) break;
                if (eq[1] == '1') {            // S<n>=1: held down (repeated every ~0.4 s while held)
                  if (holdClip != n) { holdStop(); holdClip = n; sound(SND_LOOP, n, 1); }
                  holdUntil = millis() + HOLD_TIMEOUT;
                } else if (holdClip == n) holdStop();   // S<n>=0: let go
              } break;
    case 'G': bellOn = (n == 1); sound(SND_LOOP, CLIP_BELL, bellOn); break;
    case 'V': volume = constrain(n, 0, 30); sound(SND_VOLUME, volume); settingsChanged(); break;
    case 'w': { const char* eq = strchr(c, '=');               // v2.5: w<clip>=<0..100>
                if (eq && n >= 1 && n <= NUM_CLIPVOL) { clipVol[n] = constrain(atoi(eq + 1), 0, 200); sound(SND_CLIPVOL, n, clipVol[n]); settingsChanged(); }
              } break;
    // v2.7: d<hundredths of an inch> wheel diameter, m<n> magnets per turn
    case 'd': { float dia = constrain(n / 100.0f, 2.0f, 16.0f);
                if (fabsf(dia - wheelDiaIn) > 0.004f) { wheelDiaIn = dia; wheelSetupChanged(); settingsChanged(); } } break;
    case 'm': { int mg = constrain(n, 1, 32);
                if (mg != magnets) { magnets = mg; wheelSetupChanged(); settingsChanged(); } } break;
    case 'b': bassDb = constrain(n, -12, 12); sound(SND_BASS, (uint8_t)(bassDb + 12)); settingsChanged(); break;   // v2.5
    case 'R': inaResetReq = true; break;
    case 'Z': phoneUnixMs = millis(); phoneUnix = strtoul(c + 1, nullptr, 10); break;
    case 'O': tripResetReq = true; break;
    case 'J': { int i = c[1] - '1'; if (i >= 0 && i < NUM_RELAYS) { relayOn[i] = (c[2] == '1'); digitalWrite(PIN_RELAY[i], relayOn[i] ? HIGH : LOW); } } break;
    case 'H': { int i = c[1] - '1'; if (i >= 0 && i < NUM_TEMPS) { tempLimit[i] = constrain(atoi(c + 2), 0, 150); settingsChanged(); } } break;
    case 'I': syren2Fitted = (n == 1); settingsChanged(); break;
    case 'N': { String nm = String(c + 1); nm.trim();
                if (nameOk(nm) && nm != bleName) { bleName = nm; setPrefs.putString("name", nm); configPublish(); requestRestart(); } } break;
    case 'C': { String pn = String(c + 1); pn.trim();
                bool ok = pn.length() == 0 || (pn.length() == 6 && pn.toInt() >= 0 && strspn(pn.c_str(), "0123456789") == 6);
                if (ok) { uint32_t p = pn.length() ? (uint32_t)pn.toInt() + 1 : 0;
                          if (p != setPrefs.getUInt("pin", 0)) { setPrefs.putUInt("pin", p); pinSet = p != 0; blePin = pinSet ? p - 1 : 0;
                                                                  clearBonds(); configPublish(); requestRestart(); } } } break;
    case 'W': if (wifiOn != (n == 1)) { wifiOn = (n == 1); setPrefs.putBool("wifi", wifiOn); wifiApply(); configPublish(); } break;   // v3.1
    case 'Q': { String ss = String(c + 1); ss.trim();                                  // v3.1: Wi-Fi network name (blank = Bluetooth name)
                if ((ss.length() == 0 || wifiTextOk(ss, 1, 32)) && ss != wifiSsid) { wifiSsid = ss; setPrefs.putString("ssid", ss); if (wifiOn) wifiApply(); configPublish(); } } break;
    case 'q': { String pw = String(c + 1);                                              // v3.1: Wi-Fi password, 8..63 characters
                if (wifiTextOk(pw, 8, 63) && pw != wifiPass) { wifiPass = pw; setPrefs.putString("wpa", pw); if (wifiOn) wifiApply(); configPublish(); } } break;
    case 'K': break;
  }
}

// The app's settings JSON, written to the CONFIG characteristic (long writes are put together by the BLE stack)
class CfgCB : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* ch) override {
    String v = String(ch->getValue().c_str());
    if (v.length() < 2 || v.length() > 440 || v[0] != '{') { configPublish(); return; }   // not ours: put the reply back
    portENTER_CRITICAL(&cfgMux);
    memcpy(cfgIncoming, v.c_str(), v.length()); cfgIncoming[v.length()] = 0; cfgIncomingLen = v.length(); cfgWritten = true;
    portEXIT_CRITICAL(&cfgMux);
  }
};

class ServerCB : public BLEServerCallbacks {
  void onConnect(BLEServer*) override { connected = true; }
  void onDisconnect(BLEServer*) override { connected = false; justDisconnected = true; }
};

class CmdCB : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* ch) override {
    String v = String(ch->getValue().c_str());   // core 2.x and 3.x
    char buf[72] = { 0 };   // v3.1: room for a Wi-Fi password (q + 63 characters)
    v.toCharArray(buf, sizeof(buf));
    xQueueSend(cmdQueue, buf, 0);
  }
};

// ---------------- Setup ----------------
// ---------------- Status LEDs (on the Nano itself) ----------------
//   RGB LED:  green slow blink  powered, waiting for a phone
//             green steady      phone connected
//             red steady        e-stop open
//             red fast blink    low battery, or the phone link dropped while moving
//             amber             brake on
//             blue flash        a command arrived (keep-alives don't flash)
//             purple flash      the hall sensor saw a magnet (v2.7; turns steady purple once pulses come faster than it can flash)
//   Yellow L LED: short blink once a second while the firmware runs. If it stops, the sketch has hung.
// The RGB LED is lit by pulling its pins LOW.
void rgbSet(bool r, bool g, bool b) {
  if (RGB_SWAP_GREEN_BLUE) { bool t = g; g = b; b = t; }
  digitalWrite(LED_RED, r ? LOW : HIGH);
  digitalWrite(LED_GREEN, g ? LOW : HIGH);
  digitalWrite(LED_BLUE, b ? LOW : HIGH);
}

void statusLedInit() {
  pinMode(LED_RED, OUTPUT); pinMode(LED_GREEN, OUTPUT); pinMode(LED_BLUE, OUTPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  rgbSet(false, false, false);
  digitalWrite(LED_BUILTIN, LOW);
}

void updateStatusLeds(unsigned long now) {
  static unsigned long last = 0;
  if (now - last < 20) return;
  last = now;
  bool r = false, g = false, b = false;
  bool fault = lowBatt || linkFault;
  if (estop)                 r = true;
  else if (fault)            r = (now / 125) % 2;          // 4 flashes a second
  else if (braking)          { r = true; g = true; }       // amber
  else if (connected)        g = true;
  else                       g = (now / 1000) % 2;         // 1 s on, 1 s off
  if (!estop && !fault && now - cmdFlashAt < 60) { r = false; g = false; b = true; }
  static uint32_t seenPulses = 0; static unsigned long magFlashAt = 0;   // v2.7: magnet flash
  uint32_t pulses = hallCount;           // 32-bit read is atomic on the ESP32
  if (pulses != seenPulses) { seenPulses = pulses; magFlashAt = now; }
  if (!estop && !fault && magFlashAt && now - magFlashAt < 40) { r = true; g = false; b = true; }   // purple
  rgbSet(r, g, b);
  digitalWrite(LED_BUILTIN, (now % 1000) < 80 ? HIGH : LOW);
}

void setup() {
  if (BOOT_DEBUG) {
    Serial.begin(115200);
    unsigned long t0 = millis();
    while (!Serial && millis() - t0 < 8000) delay(10);
    delay(300);
    Serial.printf("\naraTrain firmware v3.1 start-up log. Last reset: %s\n", resetName(esp_reset_reason()));
  }
  cmdQueue = xQueueCreate(16, 72);       // first: applyLights() below already queues a message for the sound board
  sndQueue = xQueueCreate(48, sizeof(SndMsg));   // v2.5: room for the per-sound volumes on connect
  bootLog("lamp PWM");
  lampPwmSetup();                        // first thing: lamps dark (they are ON while DIM is open)
  for (int i = 0; i < NUM_LAMPS; i++) lampWrite(i, 0);
  bootLog("status LEDs");
  statusLedInit();
  bootLog("relays");
  for (int i = 0; i < NUM_RELAYS; i++) { digitalWrite(PIN_RELAY[i], LOW); pinMode(PIN_RELAY[i], OUTPUT); }   // relays off
  if (!BOOT_DEBUG) Serial.begin(115200);
  bootLog("e-stop and wheel sensor inputs");
  pinMode(PIN_ESTOP, INPUT_PULLUP);
  pinMode(PIN_HALL, INPUT_PULLUP);       // the external 10k pull-up does the real work
  attachInterrupt(digitalPinToInterrupt(PIN_HALL), hallISR, FALLING);   // A3144 pulls low at each magnet
  applyLights();

  // SyRen serial. The autobaud byte is sent from loop() once traction power is on.
  bootLog("SyRen serial");
  Serial1.begin(9600, SERIAL_8N1, PIN_SYREN_RX_UNUSED, PIN_SYREN_TX);
  pinMode(PIN_DCC_A, OUTPUT); digitalWrite(PIN_DCC_A, LOW);            // v3.0: DCC out idle (both sides low: H-bridge off)
  pinMode(PIN_DCC_B, OUTPUT); digitalWrite(PIN_DCC_B, LOW);
  pinMode(PIN_SYREN2_TX, OUTPUT);                                       // v3.0: copy of the SyRen stream on D12
  esp_rom_gpio_connect_out_signal(PIN_SYREN2_TX, U1TXD_OUT_IDX, false, false);

  bootLog("settings from flash");
  settingsLoad();                        // speed limit, momentum, lamps, volume, temp limits from flash
  analogReadResolution(12);
  bootLog("temperature probes");
  for (int i = 0; i < NUM_TEMPS; i++) tempStart(i);
  tempRescanAt = millis() + 5000;

  bootLog("I2C task");
  xTaskCreatePinnedToCore(soundTask, "sound-i2c", 4096, nullptr, 1, nullptr, 0);

  bootLog("Bluetooth init");
  BLEDevice::init(bleName.c_str());
  if (pinSet) {                          // with a PIN the phone must pair, and every characteristic needs it
    BLESecurity* sec = new BLESecurity();
    sec->setStaticPIN(blePin);
    // v1.9: bond, so the phone pairs once. setStaticPIN() asks for Secure Connections WITHOUT bonding, which left
    // nothing stored here and the phone had to pair again after every power-up. Bonds are kept in flash.
    esp_ble_auth_req_t auth = ESP_LE_AUTH_REQ_SC_MITM_BOND;
    esp_ble_gap_set_security_param(ESP_BLE_SM_AUTHEN_REQ_MODE, &auth, sizeof(auth));
    uint8_t keys = ESP_BLE_ENC_KEY_MASK | ESP_BLE_ID_KEY_MASK;
    esp_ble_gap_set_security_param(ESP_BLE_SM_SET_INIT_KEY, &keys, sizeof(keys));
    esp_ble_gap_set_security_param(ESP_BLE_SM_SET_RSP_KEY, &keys, sizeof(keys));
  }
  bootLog("Bluetooth service");
  BLEServer* server = BLEDevice::createServer();
  server->setCallbacks(new ServerCB());
  BLEService* svc = server->createService(SERVICE_UUID);
  BLECharacteristic* cmd = svc->createCharacteristic(
      CMD_UUID, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
  cmd->setCallbacks(new CmdCB());
  statusChar = svc->createCharacteristic(
      STATUS_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  BLE2902* cccd = new BLE2902();
  statusChar->addDescriptor(cccd);
  configChar = svc->createCharacteristic(
      CONFIG_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_WRITE);
  configChar->setCallbacks(new CfgCB());
  if (pinSet) {
    const uint16_t enc = ESP_GATT_PERM_READ_ENC_MITM | ESP_GATT_PERM_WRITE_ENC_MITM;
    cmd->setAccessPermissions(enc); statusChar->setAccessPermissions(enc);
    cccd->setAccessPermissions(enc); configChar->setAccessPermissions(enc);
  }
  bootLog("Bluetooth settings characteristic");
  configPublish();
  bootLog("Bluetooth start");
  svc->start();
  BLEAdvertising* adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SERVICE_UUID);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();
  Serial.printf("Advertising as %s%s\n", bleName.c_str(), pinSet ? " (PIN set)" : "");
  Serial.println("To clear the Bluetooth name and PIN, send: reset ble");
  bootLog("Wi-Fi");
  wifiApply();                           // v3.1: only if Wi-Fi is switched on in the app
  configPublish();
  bootLog("setup done");
}

// ---------------- Loop ----------------
void loop() {
  unsigned long now = millis();
  static bool firstLoop = true;
  if (firstLoop) { firstLoop = false; bootLog("main loop running"); }
  updateStatusLeds(now);
  if (cfgRepublish) { cfgRepublish = false; configPublish(); }   // v2.6: the sound board came or went

  char buf[72];
  while (xQueueReceive(cmdQueue, buf, 0) == pdTRUE) handleCommand(buf);
  wtLoop(millis());                      // v3.1: WiThrottle handset
  { static bool wtWas = false; if (wtConnected != wtWas) { wtWas = wtConnected; configPublish(); } }
  // v2.1: read the clock again. handleCommand() stamps lastCmd with millis(); if that ticked past "now", now - lastCmd
  // came out as -1, which unsigned is 4294967295 ms: a false "no keep-alive" that stopped the train at random.
  now = millis();

  // v1.5: settings to flash, the app's settings JSON, restarts for a new name or PIN, recovery over USB
  if (setDirty && now - setDirtyAt > 2000) settingsSave();
  if (cfgWritten) {
    static char tmp[441];
    portENTER_CRITICAL(&cfgMux); memcpy(tmp, cfgIncoming, cfgIncomingLen + 1); cfgWritten = false; portEXIT_CRITICAL(&cfgMux);
    String v(tmp);
    if (v != appCfg) { appCfg = v; setPrefs.putString("cfg", v); }
    configPublish();
  }
  if (restartAt && (long)(now - restartAt) >= 0) {
    if (setDirty) settingsSave();
    Serial.println("Restarting to apply the new Bluetooth name or PIN");
    delay(50); ESP.restart();
  }
  if (Serial.available()) {
    static String line;
    while (Serial.available()) {
      char ch = Serial.read();
      if (ch == '\n' || ch == '\r') {
        line.trim();
        if (line.equalsIgnoreCase("reset ble")) {
          setPrefs.remove("name"); setPrefs.remove("pin"); clearBonds();
          Serial.printf("Bluetooth name and PIN cleared: back to %s with no PIN. Restarting.\n", DEVICE_NAME);
          delay(100); ESP.restart();
        }
        if (line.equalsIgnoreCase("reset wifi")) {                  // v3.1
          wifiOn = false; wifiSsid = ""; wifiPass = "";
          setPrefs.remove("wifi"); setPrefs.remove("ssid"); setPrefs.remove("wpa");
          wifiApply(); configPublish();
          Serial.println("Wi-Fi switched off, network name and password cleared.");
        }
        line = "";
      } else if (line.length() < 32) line += ch;
    }
  }

  // v2.0: a line when the Serial Monitor connects (start-up messages print before it can), then a heartbeat every 5 s
  static bool serialWas = false; static unsigned long lastBeat = 0;
  bool serialNow = (bool)Serial;
  if (serialNow && !serialWas) {
    Serial.printf("\naraTrain firmware v3.1 running. Bluetooth %s as %s. Send \"reset ble\" to clear the name and PIN.\n",
                  connected ? "connected" : "advertising", bleName.c_str());
    lastBeat = now;
  }
  serialWas = serialNow;
  if (serialNow && now - lastBeat >= 5000) {
    lastBeat = now;
    Serial.printf("[%lu s] phone %s, longest gap between commands %lu ms, throttle %d, motor %.0f, e-stop %s%s, wheel pulses %lu, %.1f mph\n",
                  now / 1000, connected ? "connected" : "not connected", cmdGapMax, targetSpeed, currentSpeed,
                  digitalRead(PIN_ESTOP) == HIGH ? "OPEN" : "closed", stopping ? ", stopping" : "",
                  (unsigned long)hallCount, groundIps * 0.0568182f);
    cmdGapMax = 0;
  }

  // v2.4: a held sound whose button stopped repeating (app closed or link lost) stops by itself
  if (holdClip && (long)(now - holdUntil) > 0) holdStop();

  // Failsafes -> controlled stop
  if (justDisconnected) {
    justDisconnected = false;
    if (ctlSrc == 0) {                 // v3.1: only if the phone was driving (a WiThrottle handset may be)
      if (targetSpeed != 0 || fabs(currentSpeed) > 0.5) linkFault = true;
      targetSpeed = 0; stopping = true;
    }
    braking = false;
    bellOn = false; sound(SND_LOOP, CLIP_BELL, 0);
    holdStop();
    delay(100);
    BLEDevice::startAdvertising();
    Serial.println(ctlSrc == 0 ? "Phone disconnected - stopping" : "Phone disconnected (the WiThrottle handset is driving)");
  }
  if (ctlSrc == 0 && targetSpeed != 0 && (long)(now - lastCmd) > (long)KEEPALIVE_TIMEOUT) {
    targetSpeed = 0; stopping = true; linkFault = true;
    diagCause = 2; diagPending = true;
    Serial.printf("No keep-alive for %lu ms - stopping\n", now - lastCmd);
  }
  // v1.9: debounced. A glitch on the e-stop wire (a motor reversing at speed) used to read as "open" for one pass
  // and stop the train. The real e-stop opens the contactor itself, so 30 ms here costs nothing in safety.
  static unsigned long estopOpenSince = 0;
  static bool estopTripped = false;
  bool estopRaw = USE_ESTOP_INPUT && digitalRead(PIN_ESTOP) == HIGH;  // contact open
  if (estopRaw) { if (!estopOpenSince) { estopOpenSince = now ? now : 1; estopTripped = false; } }
  else if (estopOpenSince) {           // closed again: tell the app how long it was open
    diagOpenMs = (uint16_t)min(now - estopOpenSince, 65000UL); diagTripped = estopTripped;
    diagCount++; diagCause = 1; diagPending = true;
    Serial.printf("E-stop input was open %u ms (%s)\n", diagOpenMs, diagTripped ? "stopped the train" : "ignored");
    estopOpenSince = 0;
  }
  estop = estopRaw && now - estopOpenSince >= ESTOP_DEBOUNCE_MS;
  if (estop) estopTripped = true;
  if (estop) {
    // Traction power is off (contactor open). Hold everything at zero; the
    // driver has to move the throttle again after the e-stop is released.
    targetSpeed = 0; stopping = true; currentSpeed = 0;
    if (syrenReady) Serial.println("E-stop open - traction power off");
    syrenReady = false;
    syrenInitAt = now + 2000;          // SyRen reboots when power returns: give it 2 s
  }
  if (!syrenReady && !estop && (long)(now - syrenInitAt) >= 0) {
    Serial1.write(0xAA);               // autobaud: every SyRen on the line locks onto our 9600 baud
    syrenReady = true;
    Serial.println("SyRen initialised");
  }

  // Battery: smoothed reading, low for 10 s -> limit speed
  // INA228 if present, else the optional A0 divider, else unknown (no low-battery limit)
  bool vbatValid = inaOk || USE_A0_FALLBACK;
  if (inaOk) vbat = inaV;
  else if (USE_A0_FALLBACK) vbat += (analogReadMilliVolts(PIN_VBAT) / 1000.0 * VBAT_DIVIDER * VBAT_CAL - vbat) * 0.02;
  if (vbatValid && vbat < VBAT_LOW_PER_12V * battBlocks()) { if (!lowSince) lowSince = now; if (now - lowSince > 10000) lowBatt = true; }
  else { lowSince = 0; lowBatt = false; }

  tempUpdate(now);
  bool tooHot = tempHot[0] || tempHot[1];

  // Speed control every 50 ms (also refreshes the SyRen command)
  if (now - lastStep >= 50) {
    float dt = (now - lastStep) / 1000.0;
    if (dt > 0.2) dt = 0.05;
    lastStep = now;
    int limit = lowBatt ? min(maxSpeed, LOW_BATT_MAX) : maxSpeed;
    if (tooHot) limit = min(limit, TEMP_HOT_MAX);
    float tgt = targetSpeed * limit / 100.0;
    if (braking || stopping) tgt = 0;
    if (!syrenReady) { tgt = 0; currentSpeed = 0; }   // never start moving the instant power returns

    bool slowing = fabs(tgt) < fabs(currentSpeed) || tgt * currentSpeed < 0;
    float secs = momentum * 1.5;                     // 0 -> full in momentum * 1.5 s
    if (slowing) {
      if (stopping)     secs = STOP_SECONDS;
      else if (braking) secs = BRAKE_SECONDS;
      else if (secs < 1.0) secs = 1.0;               // never slam to a halt with riders on
    } else if (secs < 1.0) secs = 1.0;
    float step = 100.0 * dt / secs;
    currentSpeed += constrain(tgt - currentSpeed, -step, step);
    if (fabs(currentSpeed) < 0.5 && tgt == 0) currentSpeed = 0;

    if (syrenReady) syrenDrive(currentSpeed);   // nothing is sent to an unpowered SyRen
    applyLights();
  }

  // Engine pitch on the sound module follows speed (max 10 updates/s)
  int sp = (int)round(fabs(currentSpeed));
  if (sp != lastSentSpeed && now - lastSpeedMsg >= 100) {
    lastSpeedMsg = now; lastSentSpeed = sp;
    sound(SND_SPEED, sp);
  }

  // Ground speed from the time between wheel pulses
  {
    uint32_t last, period, count;
    portENTER_CRITICAL(&hallMux);
    last = hallLastUs; period = hallPeriodUs; count = hallCount;
    portEXIT_CRITICAL(&hallMux);
    uint32_t since = micros() - last;
    float ips = 0;
    if (count >= 2 && period > 0 && since < HALL_TIMEOUT_US) {
      uint32_t p = since > period ? since : period;   // slowing down: don't wait for the next pulse
      ips = inchesPerPulse() * 1e6 / p;
    }
    groundIps += (ips - groundIps) * (ips == 0 ? 1.0f : 0.3f);
  }

  if (connected && now - lastOdoMsg >= 1000) {
    lastOdoMsg = now;
    uint32_t tot = (uint32_t)odoMetres, trip = (uint32_t)tripMetres;
    uint16_t cal = 10000;               // v2.8: always 1.0000 (the old calibration field, kept so the packet layout stays the same)
    uint8_t o[13] = { 2, (uint8_t)tot, (uint8_t)(tot >> 8), (uint8_t)(tot >> 16), (uint8_t)(tot >> 24),
                      (uint8_t)trip, (uint8_t)(trip >> 8), (uint8_t)(trip >> 16), (uint8_t)(trip >> 24),
                      (uint8_t)cal, (uint8_t)(cal >> 8), (uint8_t)magnets,
                      0 };
    statusChar->setValue(o, sizeof(o));
    statusChar->notify();
  }

  if (connected && diagPending) {       // v2.0: packet type 4, see diagCause
    diagPending = false;
    uint8_t g[6] = { 4, diagCause, (uint8_t)(diagOpenMs & 0xFF), (uint8_t)(diagOpenMs >> 8), diagCount, (uint8_t)(diagTripped ? 1 : 0) };
    statusChar->setValue(g, sizeof(g));
    statusChar->notify();
  }

  if (connected && now - lastTempMsg >= 1000) {
    lastTempMsg = now;
    int16_t t1 = isnan(tempC[0]) ? 0x7FFF : (int16_t)round(tempC[0] * 10);
    int16_t t2 = isnan(tempC[1]) ? 0x7FFF : (int16_t)round(tempC[1] * 10);
    uint8_t t[8] = { 3, (uint8_t)(t1 & 0xFF), (uint8_t)((uint16_t)t1 >> 8), (uint8_t)(t2 & 0xFF), (uint8_t)((uint16_t)t2 >> 8),
                     (uint8_t)tempLimit[0], (uint8_t)tempLimit[1],
                     (uint8_t)((tempFound[0] ? 1 : 0) | (tempFound[1] ? 2 : 0) | (tempHot[0] ? 4 : 0) | (tempHot[1] ? 8 : 0)) };
    statusChar->setValue(t, sizeof(t));
    statusChar->notify();
  }

  if (connected && now - lastStatus >= 250) {
    lastStatus = now;
    bool ina = inaOk;
    float ah = ahUsed;
    int w = (lowBatt ? 1 : 0) | (estop ? 2 : 0) | (soundOk ? 0 : 4) | (stopping && currentSpeed != 0 ? 8 : 0)
          | (ina ? 0 : 16) | (ahKnown && socPct >= 0 && socPct <= 50 ? 32 : 0)
          | (tempHot[0] ? 64 : 0) | (tempHot[1] ? 128 : 0);
    uint16_t cv = vbatValid ? (uint16_t)constrain((int)round(vbat * 100), 0, 65000) : 0xFFFF;
    int16_t  da = ina ? (int16_t)constrain((int)round(inaA * 10), -32000, 32000) : 0x7FFF;
    int16_t  wt = ina ? (int16_t)constrain((int)round(inaV * inaA), -32000, 32000) : 0x7FFF;
    uint16_t ac = ahKnown ? (uint16_t)constrain((int)round(ah * 100), 0, 65000) : 0xFFFF;
    float sp = socPct;
    uint16_t mms = (uint16_t)constrain((int)round(groundIps * 25.4), 0, 65000);
    uint8_t b[17] = { 1, (uint8_t)(int8_t)round(currentSpeed), (uint8_t)(int8_t)targetSpeed, (uint8_t)w,
                      (uint8_t)(cv & 0xFF), (uint8_t)(cv >> 8), (uint8_t)(da & 0xFF), (uint8_t)((uint16_t)da >> 8),
                      (uint8_t)(wt & 0xFF), (uint8_t)((uint16_t)wt >> 8), (uint8_t)(ac & 0xFF), (uint8_t)(ac >> 8),
                      (uint8_t)constrain((int)round(battAh), 1, 250), (uint8_t)(ahKnown && sp >= 0 ? (int)round(sp) : 0xFF),
                      (uint8_t)((socRested ? 1 : 0) | (relayOn[0] ? 2 : 0)), (uint8_t)(mms & 0xFF), (uint8_t)(mms >> 8) };
    statusChar->setValue(b, sizeof(b));
    statusChar->notify();
  }
}
