"""Generate the wiring diagram SVG figure for the araTrain Controller guide page."""

out = []
A = out.append


def box(x, y, w, h, title, sub=None, cls="bx"):
    A(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>')
    ty = y + h / 2 + (4 if not sub else -4)
    A(f'<text class="t" x="{x + w / 2}" y="{ty}" text-anchor="middle">{title}</text>')
    if sub:
        A(f'<text class="s" x="{x + w / 2}" y="{ty + 15}" text-anchor="middle">{sub}</text>')


def wire(cls, pts):
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    A(f'<path class="w {cls}" d="{d}"/>')


def dot(x, y, cls):
    A(f'<circle class="dot {cls}" cx="{x}" cy="{y}" r="4"/>')


def gnd(x, y):
    """Ground symbol hanging below (x, y)."""
    A(f'<path class="w g" d="M{x},{y} L{x},{y + 10} M{x - 9},{y + 10} L{x + 9},{y + 10} '
      f'M{x - 6},{y + 14} L{x + 6},{y + 14} M{x - 3},{y + 18} L{x + 3},{y + 18}"/>')


def pin(x, y, label, side):
    """Pin label just inside a box edge. side: l, r, t, b."""
    if side == "l":
        A(f'<text class="p" x="{x + 6}" y="{y + 4}">{label}</text>')
    elif side == "r":
        A(f'<text class="p" x="{x - 6}" y="{y + 4}" text-anchor="end">{label}</text>')
    elif side == "t":
        A(f'<text class="p" x="{x}" y="{y + 15}" text-anchor="middle">{label}</text>')
    else:
        A(f'<text class="p" x="{x}" y="{y - 7}" text-anchor="middle">{label}</text>')


def note(x, y, text, anchor="start", cls="n"):
    A(f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{text}</text>')


def flag(x, y, text, cls):
    """Net label: a small tag that a wire ends in, e.g. '12 V'."""
    w = 8 + 7 * len(text)
    A(f'<rect class="flag {cls}" x="{x - w / 2}" y="{y - 11}" width="{w}" height="20" rx="10"/>')
    A(f'<text class="fl" x="{x}" y="{y + 4}" text-anchor="middle">{text}</text>')


def cap(x, y):
    """Capacitor to ground: plates at y and y+6, ground below."""
    A(f'<path class="w g" d="M{x - 9},{y} H{x + 9} M{x - 9},{y + 6} H{x + 9} M{x},{y + 6} V{y + 14}"/>')
    gnd(x, y + 14)


def hres(x1, x2, y):
    """Horizontal resistor body between x1 and x2."""
    A(f'<rect class="bx" x="{x1}" y="{y - 6}" width="{x2 - x1}" height="12" rx="2"/>')


def npn_left(x, y):
    """NPN with its base on the right at (x, y); collector up-left, emitter down-left. Returns (collector, emitter)."""
    A(f'<circle class="bx" cx="{x - 11}" cy="{y}" r="18"/>')
    A(f'<path class="w g" d="M{x},{y - 11} V{y + 11} M{x},{y - 5} L{x - 18},{y - 16} M{x},{y + 5} L{x - 18},{y + 16}"/>')
    A(f'<polygon points="{x - 18},{y + 16} {x - 9.9},{y + 15.8} {x - 14.1},{y + 8.9}" fill="currentColor"/>')
    return (x - 18, y - 16), (x - 18, y + 16)


def resistor(x, y1, y2):
    m = (y1 + y2) / 2
    A(f'<path class="w g" d="M{x},{y1} L{x},{m - 14}"/>')
    A(f'<rect class="bx" x="{x - 6}" y="{m - 14}" width="12" height="28" rx="2"/>')
    A(f'<path class="w g" d="M{x},{m + 14} L{x},{y2}"/>')


# ---------- group frames ----------
A('<rect class="grp" x="8" y="8" width="1244" height="270" rx="14"/>')
note(22, 30, "Power and traction", cls="h")
A('<rect class="grp" x="8" y="292" width="1244" height="510" rx="14"/>')
note(22, 314, "Main controller", cls="h")
A('<rect class="grp opt" x="8" y="816" width="1244" height="300" rx="14"/>')
note(22, 838, "Sound module (optional)", cls="h")

# ---------- row 1: power and traction ----------
box(20, 44, 130, 84, "Battery 24 V", "2 × 12 V AGM, 70 Ah")
note(156, 60, "+", cls="p")
note(156, 108, "−", cls="p")
box(170, 46, 72, 28, "30 A fuse")
box(262, 40, 70, 40, "Shunt", "50 A 75 mV")
box(352, 46, 90, 28, "Key isolator")
box(478, 34, 102, 56, "Contactor", "24 V coil, 50 A")
box(620, 34, 160, 110, "SyRen 25", "address 128")
pin(620, 60, "B+", "l"); pin(620, 115, "B−", "l")
pin(780, 55, "M1", "r"); pin(780, 80, "M2", "r"); pin(780, 105, "S1", "r"); pin(780, 128, "0V", "r"); pin(700, 144, "5V", "b")
A('<circle class="bx" cx="890" cy="68" r="32"/>')
A('<text class="t" x="890" y="73" text-anchor="middle">M</text>')
note(890, 116, "350 W motor", "middle")

# heavy 24 V path
wire("v24", [(150, 60), (170, 60)])
wire("v24", [(242, 60), (262, 60)])
wire("v24", [(332, 60), (352, 60)])
wire("v24", [(442, 60), (478, 60)])
wire("v24", [(580, 60), (620, 60)])
wire("v24", [(150, 100), (164, 100), (164, 160), (606, 160), (606, 115), (620, 115)])   # B−
note(85, 146, "battery − is the", "middle", cls="n")
note(85, 160, "common ground", "middle", cls="n")
wire("v24", [(780, 55), (861, 55)])
wire("v24", [(780, 80), (861, 80)])

# e-stop and contactor coil
box(400, 196, 140, 64, "E-stop", "latching, 2 × NC")
pin(420, 196, "NC1", "t"); pin(520, 196, "NC1", "t")
pin(430, 260, "NC2", "b"); pin(510, 260, "NC2", "b")
dot(454, 60, "v24")
wire("v24t", [(454, 60), (454, 182), (420, 182), (420, 196)])
wire("v24t", [(520, 196), (520, 125), (498, 125), (498, 90)])
note(492, 120, "coil", "end")
wire("g", [(562, 90), (562, 100)]); gnd(562, 100)
gnd(430, 260)

# 24 V tap BEFORE the contactor -> 7.5 A fuse -> board J1 (24V IN) -> F1 5 A -> J2 (24V OUT) -> 24/12 V converter
# (electronics and lamps stay on during e-stop). J1 also feeds the lamp fuses F5-F7.
dot(466, 60, "v24")
wire("v24t", [(466, 60), (466, 172), (960, 172), (960, 196)])
A('<rect class="bx" x="600" y="162" width="54" height="20" rx="4"/>')
note(627, 176, "7.5 A", "middle", cls="p")
note(627, 196, "16 AWG", "middle", cls="n")
A('<rect class="bx" x="716" y="160" width="150" height="24" rx="4"/>')
note(791, 176, "board J1 → F1 5 A → J2", "middle", cls="p")
box(880, 196, 160, 54, "24 → 12 V converter", "8 A or more")
wire("g", [(900, 250), (900, 256)]); gnd(900, 256)

# 74AHCT125 output up to SyRen S1, SyRen 0V to ground
wire("sig", [(820, 335), (840, 335), (840, 105), (780, 105)])
wire("g", [(780, 128), (806, 128)]); gnd(806, 128)

# ---------- 12 V rail ----------
wire("v12", [(960, 250), (960, 284)])
wire("v12", [(470, 284), (1000, 284)])
note(996, 278, "12 V rail", "end", cls="n")
flag(890, 284, "J3 · 12V IN", "v12")                 # the main board's 12 V input terminal
# F3: 12V IN fuse on the carrier board, ahead of everything the board feeds
A('<rect class="bx" x="760" y="278" width="26" height="12" rx="2"/>')
A('<path class="w v12" d="M760,284 H786"/>')
note(694, 258, "board 12V IN (J3) splits:", "end", cls="n")
note(694, 272, "F3 1 A main · F4 5 A sound", "end", cls="n")

# ---------- row 2: main controller ----------
LAMP_Y = (400, 500, 600)          # v2.3: three lamp channels (AUX 2 removed)
box(440, 330, 200, 420, "Nano ESP32", "main controller")
pin(470, 330, "VIN", "t"); pin(600, 330, "D10", "t")
pin(620, 750, "GND", "b"); pin(440, 505, "D6", "l")
pin(640, 360, "D8", "r")
for y, p in zip(LAMP_Y, ("D2", "D3", "D4")):
    pin(640, y, p, "r")
pin(510, 750, "A4", "b"); pin(570, 750, "A5", "b")
dot(470, 284, "v12")
wire("v12", [(470, 284), (470, 330)])
wire("g", [(620, 750), (620, 756)]); gnd(620, 756)
# C2: 100 nF on the board's 12 V, by the Nano
dot(470, 306, "v12")
wire("v12", [(470, 306), (430, 306), (430, 312)]); cap(430, 312)
note(420, 320, "C2 100 nF", "end", cls="n")

# e-stop NC2 -> D10
wire("sig", [(510, 260), (510, 304), (600, 304), (600, 330)])
note(520, 296, "open = stop", cls="n")

# 74AHCT125 powered from the SyRen's own 5 V terminal (10 mA max on a 24 V battery)
wire("v5", [(700, 144), (700, 298), (790, 298), (790, 312)])
dot(700, 214, "v5")
wire("v5", [(700, 214), (676, 214), (676, 222)]); cap(676, 222)
note(666, 230, "C1 100 nF", "end", cls="n")
note(706, 240, "SyRen 5 V, max 10 mA:", cls="n")
note(706, 255, "level shifter only", cls="n")
box(700, 312, 120, 46, "74AHCT125", "1OE, 2OE → GND")
wire("sig", [(640, 360), (672, 360), (672, 335), (700, 335)])
dot(656, 360, "sig")
resistor(656, 322, 360); flag(656, 310, "3.3 V", "v12")
note(649, 332, "R5", "end", cls="n"); note(649, 346, "10k", "end", cls="n")

# INA228 battery monitor: sense wires from the shunt, I2C to the shared bus
box(200, 356, 150, 84, "INA228", "0x40 · VS 3.3 V via R8")
pin(230, 356, "IN+", "t"); pin(286, 356, "IN−", "t"); pin(326, 356, "VBUS", "t")
wire("v24t", [(270, 80), (270, 120), (230, 120), (230, 356)])
wire("v24t", [(324, 80), (324, 120), (286, 120), (286, 356)])
dot(286, 300, "v24t")
wire("v24t", [(286, 300), (326, 300), (326, 356)])
note(196, 250, "sense pair", "end", cls="n")
note(196, 265, "(twisted)", "end", cls="n")
pin(236, 440, "SDA", "b"); pin(296, 440, "SCL", "b")
wire("i2c", [(236, 440), (236, 455), (410, 455), (410, 774), (510, 774)])
wire("i2c", [(296, 440), (296, 467), (425, 467), (425, 786), (570, 786)])
dot(376, 455, "i2c"); dot(398, 467, "i2c")
resistor(376, 410, 455); resistor(398, 410, 467)
wire("g", [(376, 410), (398, 410)]); flag(387, 398, "3.3 V", "v12")
note(392, 381, "R7, R13 4.7k", "middle", cls="n")
dot(510, 774, "i2c"); dot(570, 786, "i2c")

# A3144E wheel sensor on D6: 12 V supply, open-collector output pulled up to 3.3 V
box(72, 480, 118, 50, "A3144E", "wheel sensor")
note(90, 477, "1", cls="p"); note(137, 545, "2", cls="p"); note(196, 500, "3", cls="p")
flag(84, 450, "12 V · F2 1 A", "v12")
wire("v12", [(84, 460), (84, 480)])
A('<circle class="bx" cx="36" cy="505" r="22"/>')
for i in range(8):
    import math
    a = i * math.pi / 4
    A(f'<circle class="mag" cx="{36 + 15 * math.cos(a):.1f}" cy="{505 + 15 * math.sin(a):.1f}" r="3.5"/>')
wire("g", [(131, 530), (131, 540)]); gnd(131, 540)
wire("sig", [(190, 505), (440, 505)])
dot(340, 505, "sig"); resistor(340, 505, 545); flag(340, 557, "3.3 V", "v12")
note(348, 530, "R17 10k", cls="n")
dot(300, 505, "sig"); wire("g", [(300, 505), (300, 516)]); cap(300, 516)
note(290, 524, "C3 1 nF", "end", cls="n")
# two DS18B20 temperature probes, one per 1-Wire bus: TEMP 1 on D9, TEMP 2 on D11, 4.7k pull-ups on the board
box(186, 554, 126, 40, "2 × DS18B20", "pull-ups R2, R6")
pin(440, 570, "D9", "l"); pin(440, 584, "D11", "l")
wire("sig", [(312, 570), (440, 570)]); wire("sig", [(312, 584), (440, 584)])
note(362, 606, "100 Ω series:", "middle", cls="n"); note(362, 619, "R1, R3, R4, R9", "middle", cls="n")
note(110, 584, "axle disc: 8 magnets,", "middle", cls="n")
note(110, 598, "south pole to the sensor", "middle", cls="n")

# relay K1 on D7: R19 1k base resistor, R18 100k pull-down, Q4 2N3904 low-side switch,
# D1 1N4148 across the coil; both poles in parallel = one isolated SPDT output on J15
pin(440, 700, "D7", "l")
wire("sig", [(440, 700), (348, 700)])
hres(316, 348, 700); note(332, 689, "R19 1k", "middle", cls="n")
wire("sig", [(316, 700), (268, 700)])
dot(296, 700, "sig"); resistor(296, 700, 744); gnd(296, 744)
note(304, 728, "R18 100k", cls="n")
(cx, cy), (ex, ey) = npn_left(268, 700)
note(236, 724, "Q4 2N3904", "end", cls="n")
wire("g", [(ex, ey), (ex, ey + 10)]); gnd(ex, ey + 10)
wire("g", [(cx, cy), (cx, 676), (180, 676)])
dot(215, 676, "g")
box(40, 612, 140, 90, "Relay K1", "G5V-2 DC12")
pin(180, 628, "coil +", "r"); pin(180, 676, "coil −", "r")
wire("v12", [(180, 628), (215, 628), (215, 616)]); dot(215, 628, "v12"); flag(215, 606, "12 V", "v12")
wire("g", [(215, 628), (215, 646)]); wire("g", [(215, 662), (215, 676)])
A('<polygon class="bx" points="205,662 225,662 215,646"/>'); A('<path class="w g" d="M205,646 H225"/>')
note(226, 657, "D1 1N4148", cls="n")
for x, p in ((65, "COM"), (110, "NC"), (155, "NO")):
    pin(x, 702, p, "b")
    wire("ledw", [(x, 702), (x, 720)])
note(110, 738, "J15 · isolated, 2 A at 30 V DC", "middle", cls="n")
note(110, 752, "horn, fan, smoke unit…", "middle", cls="n")

# lights: 3 channels. A switch (MOSFET module, or the transistor on the carrier board) shorts each
# LDD-350L DIM pin (PWM); drivers fed from 24 V; LED strings float between +Vout and -Vout
# aux 2 is the same circuit on the sound board (v1.4): D3 of the sound Nano, 12 V through its F1
for y, name, cls, uref, fref, jref in zip(LAMP_Y + (700,), ("front lamps", "rear lamps", "aux 1 (optional)", "aux 2 (sound board)"),
                        ("lamp", "lampR", "lampA", "lampA"), ("U3", "U2", "U1", "U1"), ("F7", "F6", "F5", "F1"), ("J14", "J13", "J12", "J3")):
    # driver: 4.7k base resistor, 100k pull-down, 2N3904 shorting DIM to ground
    if y == 700:                       # signal from the sound Nano, not this one: tag above, clear of the Nano's box
        flag(678, y - 20, "sound D3", "sig"); wire("sig", [(650, y - 10), (650, y), (652, y)])
    else:
        wire("sig", [(640, y), (652, y)])
    A(f'<rect class="bx" x="652" y="{y - 6}" width="32" height="12" rx="2"/>')
    if y != 700:
        note(668, y - 11, "4.7k", "middle", cls="n")
    wire("sig", [(684, y), (724, y)])
    dot(700, y, "sig")
    resistor(700, y, y + 40); gnd(700, y + 40)
    note(692, y + 24, "100k", "end", cls="n")
    A(f'<circle class="bx" cx="735" cy="{y}" r="18"/>')
    A(f'<path class="w g" d="M724,{y - 11} V{y + 11} M724,{y - 5} L742,{y - 16} M724,{y + 5} L742,{y + 16}"/>')
    A(f'<polygon points="742,{y + 16} 734.2,{y + 15.6} 738.2,{y + 9.2}" fill="currentColor"/>')
    wire("g", [(742, y + 16), (742, y + 28)]); gnd(742, y + 28)
    wire("sig", [(742, y - 16), (742, y - 22), (770, y - 22), (770, y), (860, y)])
    note(825, y - 6, "DIM · 3", "middle", cls="p")
    box(860, y - 25, 200, 50, "LDD-350L")
    note(866, y + 20, uref + (" (sound)" if y == 700 else ""), cls="p")
    flag(930, y - 52, "12 V from sound F1" if y == 700 else "24 V from J1", "v12" if y == 700 else "v24f")
    wire("v24t", [(930, y - 42), (930, y - 25)])
    A(f'<rect class="bx" x="925" y="{y - 40}" width="10" height="12" rx="1"/>')
    A(f'<path class="w v24t" d="M930,{y - 40} V{y - 28}"/>')
    note(920, y - 30, f"{fref} 500 mA", "end", cls="n")
    wire("g", [(1010, y + 25), (1010, y + 29)]); gnd(1010, y + 29)
    note(866, y - 9, "+Vin · 1", cls="p"); note(1004, y + 20, "−Vin · 4", "end", cls="p")
    note(1054, y - 7, "+Vout · 6", "end", cls="p"); note(1054, y + 8, "−Vout · 5", "end", cls="p")
    A(f'<path class="w ledw" d="M1060,{y - 12} H1236 V{y + 12} H1060"/>')
    for k in range(2):
        x = 1115 + 60 * k
        A(f'<polygon class="{cls}" points="{x - 9},{y - 21} {x - 9},{y - 3} {x + 9},{y - 12}"/>')
        A(f'<path class="w g" d="M{x + 9},{y - 21} L{x + 9},{y - 3}"/>')
        A(f'<path class="w g" d="M{x + 2},{y - 26} l6,-6 M{x + 8},{y - 26} l6,-6"/>')
    note(1150, y + 30, f"{name}: 2 × 1 W LED", "middle", cls="n")
    note(1067, y + 4, jref, cls="p")                   # the output terminal
note(1150, 750, "−Vout never to ground", "middle", cls="n")
note(652, 770, "each lamp: 2N3904, 4.7 kΩ base, 100 kΩ pull-down (main: Q1–Q3, R10–R12, R14–R16; sound: Q1, R1, R2)", cls="n")
note(652, 784, "transistor on = DIM shorted = lamp off; the firmware inverts the PWM", cls="n")

# optional second SyRen: same packet stream through gate 2 of the 74AHCT125; it answers to address 129
box(1070, 162, 170, 84, "SyRen 25 #2", "optional · address 129", cls="bx opt")
pin(1225, 246, "S1", "b"); pin(1070, 232, "0V", "l")
wire("g", [(1070, 232), (1056, 232)]); gnd(1056, 232)
note(1212, 262, "B+ / B− in parallel with SyRen 1", "end", cls="n")
note(1212, 275, "M1 / M2 to motor 2", "end", cls="n")
wire("sig", [(820, 350), (856, 350), (856, 300), (1225, 300), (1225, 246)])
note(1060, 294, "gate 2 → S1", "middle", cls="n")

# ---------- row 3: sound module ----------
wire("i2c", [(510, 750), (510, 910)])
wire("i2c", [(570, 750), (570, 910)])
# edge connector: main board J5 plugs into the sound board's J2 (I2C, 12 V from the main board's F4, GND)
box(470, 842, 230, 40, "J5 → J2 edge connector", "or cable: J1 (I²C), 12 V to J2")
note(460, 856, "I²C on a cable: under 30 cm, twisted with GND", "end", cls="n")
note(460, 872, "4.7 kΩ pull-ups on the main board only", "end", cls="n")
note(460, 888, "J1 pin 2 is the sound 3V3: leave it out of a cable to J8", "end", cls="n")
# sound board 12 V rail: fed through the connector from the main board's F4 (3 A)
wire("v12", [(700, 862), (1005, 862)])
note(708, 850, "12 V from main board F4 (5 A): C1 100 nF, then L1 1 µH filter", cls="n")
A('<rect class="bx" x="712" y="856" width="26" height="12" rx="5"/>')
wire("v12", [(620, 882), (620, 910)])
for x, lab, val in ((760, "C2", "470 µF 25 V"), (880, "C3", "100 nF")):
    dot(x, 862, "v12"); wire("v12", [(x, 862), (x, 876)]); cap(x, 876)
    note(x + 12, 886, f"{lab} {val}", cls="n")
note(749, 874, "+", "end", cls="p")
wire("v12", [(1005, 862), (1005, 932)])
note(1012, 905, "VDD (amp socket)", cls="n")
A('<g transform="translate(0,220)">')

box(440, 690, 200, 170, "Nano ESP32", "sound module")
pin(510, 690, "A4", "t"); pin(570, 690, "A5", "t")
pin(620, 690, "VIN", "t")
for y, p in zip((720, 750, 780), ("D5", "D6", "D7")):
    pin(640, y, p, "r")
for y, p in zip((720, 745, 770, 795), ("D10", "D11", "D12", "D13")):
    pin(440, y, p, "l")
pin(440, 840, "GND", "l")
wire("g", [(440, 840), (420, 840)]); gnd(420, 840)

box(720, 700, 160, 100, "PCM5102A", "I²S DAC")
for y, p in zip((720, 750, 780), ("BCK", "LCK", "DIN")):
    pin(720, y, p, "l")
    wire("sig", [(640, y), (720, y)])
note(800, 818, "SCK → GND, VIN 3.3 V", "middle", cls="n")

box(940, 712, 130, 76, "MAX9744", "20 W · I²C volume")
# amplifier control: its own I2C bus from the sound Nano (A0 / A1), SHDN on D2
for y, p_, x in ((826, "A0", 960), (839, "A1", 1000), (852, "D2", 1040)):
    pin(640, y, p_, "r")
    wire("i2c" if p_ != "D2" else "sig", [(640, y), (x, y), (x, 788)])
for x, lab in ((960, "SDA"), (1000, "SCL"), (1040, "SHDN")):
    pin(x, 788, lab, "b")
note(660, 878, "A0 / A1: R3, R4 4.7 kΩ to 3.3 V", cls="n")
wire("aud", [(880, 750), (940, 750)])
note(910, 742, "line", "middle", cls="n")
wire("g", [(880, 772), (940, 772)])            # dedicated audio ground: DAC GND to the amp's AGND pin
note(910, 786, "AGND", "middle", cls="n")


wire("aud", [(1070, 740), (1126, 740)])
wire("aud", [(1070, 760), (1126, 760)])
A('<rect class="bx" x="1126" y="734" width="14" height="32" rx="2"/>')
A('<path class="bx" d="M1140,734 L1164,718 L1164,782 L1140,766 Z"/>')
note(1148, 804, "speakers on the amp's terminals", "middle", cls="n")
note(1098, 732, "L / R", "middle", cls="n")

box(150, 700, 190, 110, "microSD", "Adafruit 254")
for y, p in zip((720, 745, 770, 795), ("CS", "MOSI", "MISO", "SCK")):
    pin(340, y, p, "r")
    wire("sig", [(340, y), (440, y)])
note(245, 830, "WAV clips in /sounds", "middle", cls="n")
note(245, 846, "5V pin fed 3.3 V from the sound Nano", "middle", cls="n")

A("</g>")
# ---------- legend ----------
A('<rect class="bx" x="940" y="18" width="304" height="134" rx="8"/>')
leg = [("v24", "24 V main (12 AWG)"), ("v24t", "24 V light wire"), ("v12", "12 V"), ("v5", "5 V"),
       ("sig", "3.3 V signal"), ("i2c", "I²C"), ("aud", "audio"), ("ledw", "LED output")]
for i, (cls, label) in enumerate(leg):
    cx = 954 + (i // 4) * 158
    cy = 38 + (i % 4) * 22
    wire(cls, [(cx, cy), (cx + 26, cy)])
    note(cx + 34, cy + 4, label)
gnd(954, 128)
note(968, 144, "ground (battery −)")

svg = "\n".join(out)
figure = f'''<figure class="wd">
  <div class="scroll"><svg viewBox="0 0 1260 1130" role="img" aria-label="Wiring diagram: battery through fuse, key isolator and contactor to the SyRen 25 and motor; the 24 volt supply from before the contactor goes through a 7.5 A fuse to the carrier board's 24 V input, which feeds the three lamp fuses and, through a 5 A fuse, the board's 24 V output to a 24 to 12 volt converter; the converter feeds the carrier board's 12 V input, which splits into a 1 A fuse for the main board (Nano ESP32 main controller, and the wheel sensor through a further 1 A fuse) and a 5 A fuse for the sound module and amplifier; the main controller drives the SyRen through a 74AHCT125, reads battery volts and amps from an INA228 across a shunt, counts wheel pulses from an A3144E hall sensor on D6, reads two optional DS18B20 temperature probes on D9 and D11 (each with 100 ohm series resistors in its 3.3 V and data lines), dims up to three LDD-350L lamp drivers on the main board and a fourth (aux 2) on the sound board, each with its own 500 mA fuse, through a 2N3904 transistor on each DIM pin (4.7 kilohm base resistor, 100 kilohm pull-down), can drive an optional second SyRen 25 at address 129 from the same signal, reads the e-stop on D10, switches a relay on D7 whose isolated contacts (COM, NC, NO; 2 A at 30 V DC) can run an accessory, and talks I2C to the optional sound module through an edge connector that also carries 12 volts; the sound board filters its 12 V with a 1 microhenry inductor and 470 microfarad and 100 nanofarad capacitors, runs a dedicated audio ground from the DAC to the amplifier's AGND pin, and drives a PCM5102A DAC and an Adafruit MAX9744 amplifier mounted on the sound board, whose volume it sets over its own I2C bus on A0 and A1 with shutdown on D2, with the speakers on the amplifier's own terminals, and reads a microSD card.">
{svg}
  </svg></div>
  <figcaption>The electronics take their power from before the contactor. Pressing the e-stop opens the contactor, which cuts traction power to the SyRen and motor, and tells the main controller to hold the throttle at zero. Bluetooth, lights and the battery reading keep working. The key isolator turns everything off. Every board, module and converter ground joins the battery negative. On a phone, scroll the diagram sideways.</figcaption>
</figure>'''

css = """.wd{margin:20px 0 8px}
.wd svg{display:block;width:100%;min-width:980px;height:auto;color:var(--ink);font-family:Barlow,system-ui,sans-serif}
.wd .bx{fill:var(--card);stroke:currentColor;stroke-width:1.5}
.wd .grp{fill:none;stroke:var(--line);stroke-width:1.5}
.wd .grp.opt{stroke-dasharray:8 6}
.wd .t{font-size:14px;font-weight:600;fill:currentColor}
.wd .s,.wd .n{font-size:12px;fill:var(--mute)}
.wd .p{font-size:12px;font-weight:600;fill:currentColor}
.wd .h{font:700 18px "Barlow Condensed",Barlow,sans-serif;fill:currentColor}
.wd .w{fill:none;stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round}
.wd .g{stroke:currentColor;stroke-width:1.8}
.wd .v24{stroke:#d7262e;stroke-width:5}.wd .dot.v24{fill:#d7262e}
.wd .v24t{stroke:#d7262e}
.wd .v12{stroke:#e8890c}.wd .dot.v12{fill:#e8890c}
.wd .v5{stroke:#8e44ad}
.wd .sig{stroke:#2f7de1}.wd .dot.sig{fill:#2f7de1}
.wd .i2c{stroke:#1f9d55;stroke-width:3}.wd .dot.i2c{fill:#1f9d55}
.wd .dot.v24t{fill:#d7262e}
.wd .aud{stroke:#00a3a3}
.wd .dot{stroke:none}
.wd .lamp{fill:#ffd65a;stroke:currentColor;stroke-width:1.5}
.wd .mag{fill:#d7262e}
.wd .bx.opt{stroke-dasharray:6 5}
.wd .lampA{fill:#f2f2ee;stroke:currentColor;stroke-width:1.2}
.wd .lampR{fill:#ff4a4a;stroke:currentColor;stroke-width:1.2}
.wd .lamp{fill:#ffd65a;stroke:currentColor;stroke-width:1.2}
.wd .ledw{stroke:#c79a00}
.wd .flag.v24f{stroke:#d7262e}
.wd .flag{fill:var(--card);stroke-width:2}.wd .flag.v12{stroke:#e8890c}
.wd .fl{font-size:12px;font-weight:600;fill:currentColor}
.wd .fl2{font-size:12px;font-weight:600;fill:#d7262e}
.wd figcaption{font-size:14px;color:var(--mute);margin-top:8px;max-width:75ch}"""

open("/home/claude/wiring_figure.html", "w").write(figure)
open("/home/claude/wiring_css.txt", "w").write(css)
print(len(figure))
