"""Generate the wiring diagram SVG figure (main controller v3.0, expansion board v2.0) for the guide page and the README."""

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



import math


def lamp(y, src_pts, name, cls, uref, jref, supply_flag, fref, notes=()):
    """One LED channel: 4.7k base resistor, 100k pull-down, 2N3904 shorting the LDD-350L's DIM pin, LEDs floating."""
    wire("sig", src_pts + [(712, y)])
    A(f'<rect class="bx" x="712" y="{y - 6}" width="32" height="12" rx="2"/>')
    note(728, y - 11, "4.7k", "middle", cls="n")
    wire("sig", [(744, y), (784, y)])
    dot(760, y, "sig")
    resistor(760, y, y + 40); gnd(760, y + 40)
    note(752, y + 24, "100k", "end", cls="n")
    A(f'<circle class="bx" cx="795" cy="{y}" r="18"/>')
    A(f'<path class="w g" d="M784,{y - 11} V{y + 11} M784,{y - 5} L802,{y - 16} M784,{y + 5} L802,{y + 16}"/>')
    A(f'<polygon points="802,{y + 16} 794.2,{y + 15.6} 798.2,{y + 9.2}" fill="currentColor"/>')
    wire("g", [(802, y + 16), (802, y + 28)]); gnd(802, y + 28)
    wire("sig", [(802, y - 16), (802, y - 22), (830, y - 22), (830, y), (860, y)])
    box(860, y - 25, 200, 50, "LDD-350L")
    note(866, y + 20, uref, cls="p")
    flag(930, y - 68, supply_flag[0], supply_flag[1])
    wire("v24t" if supply_flag[1] == "v24f" else "v12", [(930, y - 58), (930, y - 25)])
    A(f'<rect class="bx" x="924" y="{y - 53}" width="12" height="22" rx="2"/>')
    note(918, y - 38, f"{fref} 500 mA", "end", cls="n")
    wire("g", [(1010, y + 25), (1010, y + 29)]); gnd(1010, y + 29)
    note(866, y + 5, "DIM · 3", cls="p")
    note(866, y - 9, "+Vin · 1", cls="p"); note(1004, y + 20, "−Vin · 4", "end", cls="p")
    note(1054, y - 7, "+Vout · 6", "end", cls="p"); note(1054, y + 8, "−Vout · 5", "end", cls="p")
    A(f'<path class="w ledw" d="M1060,{y - 12} H1236 V{y + 12} H1060"/>')
    for k in range(2):
        x = 1115 + 60 * k
        A(f'<polygon class="{cls}" points="{x - 9},{y - 21} {x - 9},{y - 3} {x + 9},{y - 12}"/>')
        A(f'<path class="w g" d="M{x + 9},{y - 21} L{x + 9},{y - 3}"/>')
        A(f'<path class="w g" d="M{x + 2},{y - 26} l6,-6 M{x + 8},{y - 26} l6,-6"/>')
    note(1067, y + 4, jref, cls="p")
    note(1150, y + 30, name, "middle", cls="n")
    for i, t in enumerate(notes):
        note(1150, y + 44 + 14 * i, t, "middle", cls="n")


# ---------- group frames ----------
A('<rect class="grp" x="8" y="8" width="1244" height="270" rx="14"/>')
note(22, 30, "Power and traction", cls="h")
A('<rect class="grp" x="8" y="292" width="1244" height="670" rx="14"/>')
note(22, 314, "Main controller v3.0", cls="h")


# ---------- row 1: power and traction ----------
box(20, 44, 130, 84, "Battery 24 V", "2 × 12 V AGM, 70 Ah")
note(143, 64, "+", "end", cls="p")
note(143, 113, "−", "end", cls="p")
box(170, 46, 72, 28, "30 A fuse")
box(262, 40, 70, 40, "Shunt", "50 A 75 mV")
box(352, 46, 90, 28, "Key isolator")
box(478, 34, 102, 56, "Contactor", "24 V coil, 50 A")
box(620, 34, 160, 110, "SyRen 25", "address 128")
pin(620, 60, "B+", "l"); pin(620, 115, "B−", "l")
pin(780, 55, "M1", "r"); pin(780, 80, "M2", "r"); pin(780, 105, "S1", "r"); pin(780, 128, "0V", "r")
note(700, 158, "5V terminal: leave unconnected", "middle", cls="n")
A('<circle class="bx" cx="890" cy="68" r="32"/>')
A('<text class="t" x="890" y="73" text-anchor="middle">M</text>')
note(890, 116, "350 W motor", "middle")

wire("v24", [(150, 60), (170, 60)])
wire("v24", [(242, 60), (262, 60)])
wire("v24", [(332, 60), (352, 60)])
wire("v24", [(442, 60), (478, 60)])
wire("v24", [(580, 60), (620, 60)])
wire("neg", [(150, 100), (164, 100), (164, 148), (606, 148), (606, 115), (620, 115)])
note(85, 146, "battery − is the", "middle", cls="n")
note(85, 160, "common ground", "middle", cls="n")
wire("v24", [(780, 55), (861, 55)])
wire("v24", [(780, 80), (861, 80)])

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
dot(466, 60, "v24")
wire("v24t", [(466, 60), (466, 172), (960, 172), (960, 196)])
A('<rect class="bx" x="600" y="162" width="54" height="20" rx="4"/>')
note(627, 176, "7.5 A", "middle", cls="p")
note(627, 196, "16 AWG", "middle", cls="n")
wire("sig", [(922, 352), (934, 352), (934, 300), (840, 300), (840, 105), (780, 105)])   # gate 1 -> J14 -> SyRen S1
A('<rect class="bx" x="716" y="160" width="150" height="24" rx="4"/>')
note(791, 176, "board J1 → F1 5 A → J2", "middle", cls="p")
box(880, 196, 160, 54, "24 → 12 V converter", "8 A or more")
wire("g", [(900, 250), (900, 256)]); gnd(900, 256)
wire("g", [(780, 128), (806, 128)]); gnd(806, 128)
note(812, 99, "J14", "middle", cls="p")

# ---------- 12 V rail ----------
wire("v12", [(960, 250), (960, 284)])
wire("v12", [(470, 284), (1000, 284)])
note(968, 270, "12 V rail", cls="n")
flag(890, 284, "J3 · 12V IN", "v12")
A('<rect class="bx" x="800" y="278" width="26" height="12" rx="2"/>')
note(813, 273, "F3 1 A", "middle", cls="p")

# ---------- row 2: main controller ----------
NANO_Y1, NANO_Y2 = 330, 910
box(440, NANO_Y1, 200, NANO_Y2 - NANO_Y1, "Nano ESP32", "main controller")
pin(470, 330, "VIN", "t"); pin(600, 330, "D10", "t")
pin(620, 910, "GND", "b"); pin(440, 475, "D6", "l")
pin(510, 910, "A4", "b"); pin(570, 910, "A5", "b")
dot(470, 284, "v12")
wire("v12", [(470, 284), (470, 330)])
wire("g", [(620, 910), (620, 916)]); gnd(620, 916)

# e-stop NC2 -> D10 (J12)
wire("sig", [(510, 260), (510, 304), (600, 304), (600, 330)])
note(520, 321, "open = stop", cls="n"); note(516, 276, "J12", cls="p")

# U1: the board's own 5 V (R-78E5.0-0.5) from the fused 12 V; feeds the level shifter, J11's + and J9's 5V
dot(740, 284, "v12"); wire("v12", [(740, 284), (740, 290)])
box(692, 290, 112, 40, "5 V reg", "U1 · C2, C3 10 µF")
wire("v5", [(804, 310), (842, 310), (842, 340)])
note(808, 305, "+5V", cls="n")

# 74AHCT125 (U4) gates 1 and 2: D8 -> SyRen 1 (J14), D12 -> SyRen 2 (J15), each with a 10k idle pull-up
box(812, 340, 110, 46, "74AHCT125", "U4 · gates 1, 2")
for y, p, r in ((352, "D8", "R9"), (374, "D12", "R10")):
    pin(640, y, p, "r")
    wire("sig", [(640, y), (812, y)])
dot(660, 352, "sig"); resistor(660, 318, 352); flag(660, 306, "3.3 V", "v33")
dot(660, 374, "sig"); resistor(660, 374, 408); flag(660, 420, "3.3 V", "v33")
note(670, 342, "R9 10k", cls="n"); note(670, 398, "R10 10k", cls="n")
# gate 2 -> J15 -> optional second SyRen
box(1070, 162, 170, 84, "SyRen 25 #2", "optional · address 129", cls="bx opt")
pin(1225, 246, "S1", "b"); pin(1070, 232, "0V", "l")
wire("g", [(1070, 232), (1056, 232)]); gnd(1056, 232)
note(1212, 262, "B+ / B− in parallel with SyRen 1", "end", cls="n")
note(1212, 275, "M1 / M2 to motor 2", "end", cls="n")
wire("sig", [(922, 374), (948, 374), (948, 312), (1225, 312), (1225, 246)])
note(1080, 328, "gate 2 → J15 → S1", "middle", cls="n")

# INA228 (J7): sense wires from the shunt, I2C to the shared bus
box(200, 356, 150, 84, "INA228", "J7 · VS via R14 100 Ω")
pin(230, 356, "IN+", "t"); pin(286, 356, "IN−", "t"); pin(326, 356, "VBUS", "t")
wire("v24t", [(270, 80), (270, 120), (230, 120), (230, 356)])
wire("v24t", [(324, 80), (324, 120), (286, 120), (286, 356)])
dot(286, 300, "v24t")
wire("v24t", [(286, 300), (326, 300), (326, 356)])
note(196, 250, "sense pair", "end", cls="n")
note(196, 265, "(twisted)", "end", cls="n")
pin(236, 440, "SDA", "b"); pin(296, 440, "SCL", "b")
wire("i2c", [(296, 440), (296, 455), (425, 455), (425, 926), (570, 926)])     # SCL -> A5
wire("i2c", [(236, 440), (236, 467), (410, 467), (410, 938), (510, 938)])     # SDA -> A4
dot(376, 455, "i2c"); resistor(376, 395, 455)                                 # R11: SCL pull-up
wire("v33", [(340, 507), (340, 649)])
wire("v33", [(340, 579), (300, 579)]); flag(278, 579, "3.3 V", "v33")
dot(340, 545, "v33"); wire("v33", [(340, 545), (360, 545)]); hres(360, 392, 545)   # R8: SDA pull-up
wire("i2c", [(392, 545), (410, 545)]); dot(410, 545, "i2c"); note(376, 537, "R8 4.7k", "middle", cls="n")
pin(440, 395, "3V3", "l")
wire("v33", [(440, 395), (376, 395), (376, 380), (350, 380)])
dot(376, 395, "v33")
pin(350, 380, "VS", "r")
note(392, 372, "R11 4.7k", "middle", cls="n")
wire("i2c", [(510, 910), (510, 938)]); wire("i2c", [(570, 910), (570, 926)])
dot(510, 938, "i2c"); dot(570, 926, "i2c")
note(30, 914, "J9: a second I²C header on the same bus:", cls="n"); note(30, 928, "GND, 3V3 (through R14, shared with J7), SDA, SCL, 5V", cls="n")

# A3144E wheel sensor (J4) on D6: 12 V through F2, open-collector output pulled up to 3.3 V by R1, C1 1 nF
box(72, 450, 118, 50, "A3144E", "wheel sensor · J4")
note(90, 447, "1", cls="p"); note(137, 515, "2", cls="p"); note(196, 470, "3", cls="p")
flag(84, 420, "12 V · F2 500 mA", "v12")
wire("v12", [(84, 430), (84, 450)])
A('<circle class="bx" cx="36" cy="475" r="22"/>')
for i in range(8):
    a = i * math.pi / 4
    A(f'<circle class="mag" cx="{36 + 15 * math.cos(a):.1f}" cy="{475 + 15 * math.sin(a):.1f}" r="3.5"/>')
wire("g", [(131, 500), (131, 510)]); gnd(131, 510)
wire("sig", [(190, 475), (440, 475)])
dot(340, 475, "sig"); resistor(340, 475, 507)
note(348, 500, "R1 10k", cls="n")
dot(300, 475, "sig"); wire("g", [(300, 475), (300, 486)]); cap(300, 486)
note(290, 494, "C1 1 nF", "end", cls="n")
# two DS18B20 probes: TEMP 1 (J6) on D9, TEMP 2 (J8) on A3
for y, n, jref, pin_, rv, rd, rp in ((615, 1, "J6", "D9", "R2", "R4", "R3"), (685, 2, "J8", "A3", "R5", "R7", "R6")):
    box(30, y - 20, 100, 40, "DS18B20", f"TEMP {n} · {jref}")
    wire("v33", [(130, y - 12), (140, y - 12)]); hres(140, 172, y - 12); wire("v33", [(172, y - 12), (190, y - 12)])
    note(156, y - 21, f"{rv} 100 Ω", "middle", cls="n")
    wire("sig", [(130, y), (262, y)]); hres(262, 294, y); wire("sig", [(294, y), (440, y)])
    note(278, y - 9, f"{rd} 100 Ω", "middle", cls="n")
    pin(440, y, pin_, "l")
    dot(385, y, "sig")
    resistor(385, y - 36, y)
    note(377, y - 21, rp, "end", cls="n"); note(377, y - 8, "4.7k", "end", cls="n")
    wire("v33", [(340, y - 36), (385, y - 36)])
    if n == 1: dot(340, y - 36, "v33")
    wire("g", [(130, y + 12), (138, y + 12)]); gnd(138, y + 12)
wire("v33", [(190, 673), (190, 579), (256, 579)]); dot(190, 603, "v33")
note(100, 536, "axle disc: 8 magnets,", "middle", cls="n")
note(100, 549, "south pole to the sensor", "middle", cls="n")

# relay K1 on D7: R18 1k base, R19 100k pull-down, Q3 2N3904, D1 1N4148; both poles in parallel on J10
A('<g transform="translate(0,110)">')
pin(440, 700, "D7", "l")
wire("sig", [(440, 700), (348, 700)])
hres(316, 348, 700); note(332, 689, "R18 1k", "middle", cls="n")
wire("sig", [(316, 700), (268, 700)])
dot(296, 700, "sig"); resistor(296, 700, 744); gnd(296, 744)
note(304, 728, "R19 100k", cls="n")
(cx, cy), (ex, ey) = npn_left(268, 700)
note(236, 724, "Q3 2N3904", "end", cls="n")
wire("g", [(ex, ey), (ex, ey + 10)]); gnd(ex, ey + 10)
wire("g", [(cx, cy), (cx, 676), (180, 676)])
dot(215, 676, "g")
box(40, 612, 140, 90, "Relay K1", "G5V-2 DC12")
pin(180, 628, "coil +", "r"); pin(180, 676, "coil −", "r")
wire("v12", [(180, 628), (215, 628), (215, 606), (251, 606)]); dot(215, 628, "v12"); flag(300, 606, "12 V · F3 1 A", "v12")
wire("g", [(215, 628), (215, 646)]); wire("g", [(215, 662), (215, 676)])
A('<polygon class="bx" points="205,662 225,662 215,646"/>'); A('<path class="w g" d="M205,646 H225"/>')
note(226, 657, "D1 1N4148", cls="n")
for x, p in ((65, "COM"), (110, "NC"), (155, "NO")):
    pin(x, 702, p, "b")
    wire("ledw", [(x, 702), (x, 720)])
note(110, 738, "J10 · isolated, 2 A at 30 V DC", "middle", cls="n")
note(110, 752, "horn, fan, smoke unit…", "middle", cls="n")
A("</g>")

# two lamp channels on the main board, fed from 24 V (J1)
pin(640, 460, "D2", "r"); pin(640, 590, "D3", "r")
lamp(460, [(640, 460)], "front lamps: 2 × 1 W LED", "lamp", "U2", "J16", ("24 V from J1", "v24f"), "F5")
lamp(590, [(640, 590)], "rear lamps: 2 × 1 W LED", "lampR", "U3", "J17", ("24 V from J1", "v24f"), "F6",
     notes=("−Vout never to ground",))
note(652, 660, "each lamp: 2N3904, 4.7 kΩ base, 100 kΩ pull-down (Q1, Q2, R12, R13, R15, R16)", cls="n")
note(652, 674, "transistor on = DIM shorted = lamp off; the firmware inverts the PWM", cls="n")

# RC receiver (J11): S into D0 through R17 1k, D2 BAT85 clamp to 3V3; T (telemetry) from A1 through R20 1k
RCY = 744
pin(640, RCY, "D0", "r"); pin(640, RCY + 26, "A1", "r")
wire("sig", [(640, RCY), (712, RCY)]); hres(712, 744, RCY); wire("sig", [(744, RCY), (880, RCY)])
note(728, RCY + 16, "R17 1k", "middle", cls="n")
dot(690, RCY, "sig"); wire("sig", [(690, RCY), (690, RCY - 12)])
A(f'<polygon class="bx" points="680,{RCY - 12} 700,{RCY - 12} 690,{RCY - 28}"/>')
A(f'<path class="w g" d="M680,{RCY - 28} H700"/>')
wire("v33", [(690, RCY - 28), (690, RCY - 36)]); flag(690, RCY - 46, "3.3 V", "v33")
note(704, RCY - 22, "D2 BAT85", cls="n")
wire("sig", [(640, RCY + 26), (712, RCY + 26)]); hres(712, 744, RCY + 26); wire("sig", [(744, RCY + 26), (880, RCY + 26)])
note(728, RCY + 17 + 26, "R20 1k", "middle", cls="n")
box(880, RCY - 22, 150, 62, "RC receiver", "J11")
pin(880, RCY, "S", "l"); pin(880, RCY + 26, "T", "l")
pin(1030, RCY - 6, "+", "r"); pin(1030, RCY + 24, "−", "r")
wire("v5", [(1030, RCY - 6), (1050, RCY - 6)]); flag(1066, RCY - 6, "+5V", "v5")
wire("g", [(1030, RCY + 24), (1046, RCY + 24), (1046, RCY + 28)]); gnd(1046, RCY + 28)
note(1092, RCY - 2, "SBUS, iBUS,", cls="n")
note(1092, RCY + 12, "CRSF/ELRS, SRXL2", cls="n")
note(1092, RCY + 26, "T: telemetry", cls="n")
note(1092, RCY + 40, "servo lead: S + −", cls="n")

# DCC: A6 / A7 through U4 gates 3 and 4 to J13 (for an external booster) and the on-board DRV8871 (U5) -> J18 TRACK
DY = 840
pin(640, DY, "A6", "r"); pin(640, DY + 24, "A7", "r")
box(690, DY - 18, 110, 60, "74AHCT125", "U4 · gates 3, 4")
wire("sig", [(640, DY), (690, DY)]); wire("sig", [(640, DY + 24), (690, DY + 24)])
for y in (DY, DY + 24):
    wire("sig", [(800, y), (880, y)])
dot(830, DY, "sig"); dot(846, DY + 24, "sig")
wire("sig", [(830, DY), (830, DY + 58), (846, DY + 58)]); wire("sig", [(846, DY + 24), (846, DY + 58)])
flag(890, DY + 58, "J13 · DCC OUT", "v5")
box(880, DY - 26, 150, 76, "DRV8871", "U5")
pin(880, DY, "IN1", "l"); pin(880, DY + 24, "IN2", "l")
pin(1030, DY - 12, "VM", "r"); pin(1030, DY + 18, "OUT1", "r"); pin(1030, DY + 38, "OUT2", "r")
wire("v12", [(1030, DY - 12), (1070, DY - 12)])
A(f'<rect class="bx" x="1070" y="{DY - 18}" width="24" height="12" rx="2"/>')
note(1082, DY - 23, "F7 2 A", "middle", cls="p")
wire("v12", [(1094, DY - 12), (1110, DY - 12)]); flag(1150, DY - 12, "12 V · F3", "v12")
for y in (DY + 18, DY + 38):
    wire("ledw", [(1030, y), (1170, y)])
note(1176, DY + 32, "J18", cls="p")
note(1240, DY + 64, "TRACK: to the decoder's track inputs", "end", cls="n")
note(690, DY - 26, "DCC firmware still to come", "start", cls="n")

# ---------- expansion board ----------
for x in (510, 570):
    wire("i2c", [(x, 926 if x == 570 else 938), (x, 1090)])
A('<g transform="translate(0,30)">')
A('<rect class="grp opt" x="8" y="948" width="1244" height="850" rx="14"/>')
note(22, 970, "Expansion board v2.0 (optional)", cls="h")
A('<rect class="bx" x="470" y="908" width="230" height="60" rx="8"/>')
A('<path class="w g" d="M470,939 H700" stroke-dasharray="4 3"/>')
note(585, 929, "J5 · main board edge", "middle", cls="t")
note(585, 959, "J3 · expansion board edge", "middle", cls="t")
# main board side: 12V IN (J3) -> F4 5 A -> J5
flag(780, 876, "12 V IN · J3", "v12")
wire("v12", [(734, 876), (680, 876), (680, 908)])
A('<rect class="bx" x="674" y="882" width="12" height="20" rx="2"/>')
note(692, 898, "F4 5 A", cls="p")
note(460, 990, "or a cable: I²C to J4, 12 V to J3", "end", cls="n")
note(460, 1004, "I²C on a cable: under 30 cm, twisted with GND", "end", cls="n")
note(460, 1018, "4.7 kΩ pull-ups on the main board only", "end", cls="n")
# expansion side: J3 -> +12V_RAW (C1) -> L1 1 µH -> +12V (C4 470 µF, C8 100 nF) -> Nano VIN and J1 12V OUT
EY = 954
wire("v12", [(700, EY), (822, EY)])
A(f'<path class="w v12" d="M822,{EY} a5,5 0 0 1 10,0 a5,5 0 0 1 10,0 a5,5 0 0 1 10,0 a5,5 0 0 1 10,0"/>')
note(842, EY - 12, "L1 1 µH", "middle", cls="n")
wire("v12", [(862, EY), (1060, EY)])
note(712, EY - 9, "+12V_RAW", cls="n")
note(917, EY - 9, "+12V", "middle", cls="n")
dot(744, EY, "v12"); wire("v12", [(744, EY), (744, EY + 12)]); cap(744, EY + 12)
note(744, EY + 60, "C1 100 nF", "middle", cls="n")
for x in (882, 952):
    dot(x, EY, "v12"); wire("v12", [(x, EY), (x, EY + 12)]); cap(x, EY + 12)
note(882, EY + 60, "C4 470 µF", "middle", cls="n")
note(954, EY + 60, "C8 100 nF", "middle", cls="n")
note(871, EY + 10, "+", "end", cls="p")
flag(1110, EY, "J1 · 12V OUT", "v12")
dot(1010, EY, "v12")
wire("v12", [(1010, EY), (1010, 1030), (660, 1030), (660, 1080), (640, 1080)])

NX1, NY1, NY2 = 440, 1060, 1750
box(440, NY1, 200, NY2 - NY1, "Nano ESP32", "expansion")
pin(510, NY1, "A4", "t"); pin(570, NY1, "A5", "t")
pin(640, 1080, "VIN", "r")
pin(620, NY2, "GND", "b"); wire("g", [(620, NY2), (620, NY2 + 6)]); gnd(620, NY2 + 6)

# LED drivers 3-6: LED V IN (J2, 6-36 V, separate from the 12 V) -> F1-F4 -> U1-U4, dimmed from D3, D2, D9, D8
for k, (y, p_, j, cls_) in enumerate(((1122, "D3", "J6", "lampA"), (1242, "D2", "J7", "lampA"), (1362, "D9", "J8", "lampA"), (1482, "D8", "J9", "lampA"))):
    pin(640, y, p_, "r")
    lamp(y, [(640, y)], f"LED {k + 3}: 2 × 1 W LED", cls_, f"U{k + 1}", j,
         ("LED V IN · J2 · 6–36 V" if k == 0 else "LED V IN · J2", "v24f"), f"F{k + 1}",
         notes=("−Vout never to ground",) if k == 3 else ())
note(652, 1558, "each: 2N3904 (Q1–Q4), 4.7 kΩ base (R3–R6), 100 kΩ pull-down (R8–R11) · firmware still to come", cls="n")

# PCM5102A DAC (M1): I2S from D5 / D6 / D7, 3.3 V from the Nano, XSMT on D4, line out on its own 3.5 mm jack
DAY = 1610
box(760, DAY - 14, 170, 128, "PCM5102A", "M1 · I²S DAC")
for y, p, q in ((DAY, "D5", "BCK"), (DAY + 24, "D6", "LCK"), (DAY + 48, "D7", "DIN"), (DAY + 72, "D4", "XSMT")):
    pin(640, y, p, "r"); pin(760, y, q, "l")
    wire("sig", [(640, y), (760, y)])
pin(760, DAY + 100, "VIN", "l"); pin(640, DAY + 100, "3V3", "r")
wire("v33", [(640, DAY + 100), (760, DAY + 100)])
note(845, DAY + 132, "SCK → GND · R1 10k holds XSMT low (muted) until D4 goes high", "middle", cls="n")
pin(930, DAY + 100, "GND", "r"); wire("g", [(930, DAY + 100), (950, DAY + 100), (950, DAY + 106)]); gnd(950, DAY + 106)
wire("aud", [(930, DAY + 20), (1000, DAY + 20)]); wire("aud", [(930, DAY + 40), (1000, DAY + 40)])
note(965, DAY + 12, "L / R", "middle", cls="n")
A(f'<rect class="bx" x="1000" y="{DAY + 10}" width="40" height="40" rx="4"/>')
note(1020, DAY + 35, "jack", "middle", cls="n")
note(1050, DAY + 26, "3.5 mm jack on the module:", cls="n")
note(1050, DAY + 40, "line out to an external amplifier", cls="n")

# microSD (M2): SPI on D10-D13, its 5V pin fed 3.3 V
box(40, 1080, 300, 104, "microSD", "M2 · Adafruit 254")
for y, p, q in ((1094, "D10", "CS"), (1116, "D11", "DI (MOSI)"), (1138, "D12", "DO (MISO)"), (1160, "D13", "CLK (SCK)")):
    pin(340, y, q, "r"); pin(440, y, p, "l")
    wire("sig", [(340, y), (440, y)])
pin(130, 1184, "5V", "b"); wire("v33", [(130, 1184), (130, 1196)]); flag(130, 1206, "3.3 V", "v33")
pin(210, 1184, "GND", "b"); wire("g", [(210, 1184), (210, 1196)]); gnd(210, 1196)
note(240, 1206, "WAV clips in /sounds", cls="n")

# decoder function inputs (J5): a DCC decoder's function outputs light the PC847's LEDs; A0-A3 read them
box(40, 1240, 80, 126, "J5", None)
note(30, 1232, "DECODER FN IN", cls="p")
for i, (p, y) in enumerate((("+", 1256), ("1", 1280), ("2", 1302), ("3", 1324), ("4", 1346))):
    pin(120, y, p, "r")
box(200, 1262, 140, 96, "PC847", "U5 · 4 × opto")
wire("sig", [(120, 1256), (150, 1256)]); hres(150, 182, 1256); wire("sig", [(182, 1256), (270, 1256), (270, 1262)])
note(166, 1247, "4 × 2.2k", "middle", cls="n")
for i, y in enumerate((1280, 1302, 1324, 1346)):
    wire("sig", [(120, y), (200, y)])
    wire("sig", [(340, y), (440, y)])
    pin(440, y, f"A{i}", "l")
note(30, 1386, "decoder output on = A0–A3 low (internal pull-ups)", cls="n")
note(30, 1400, "+ to the decoder's common positive (blue wire),", cls="n"); note(30, 1414, "1–4 to its function outputs · firmware still to come", cls="n")
note(30, 1428, "J4: I²C header for cable use (GND, 3V3, SDA, SCL)", cls="n")
A("</g>")

# ---------- legend ----------
A('<rect class="bx" x="940" y="18" width="304" height="134" rx="8"/>')
leg = [("v24", "24 V main (12 AWG)"), ("v24t", "24 V light wire"), ("v12", "12 V"), ("v5", "5 V"), ("v33", "3.3 V supply"),
       ("sig", "3.3 V signal"), ("i2c", "I²C"), ("aud", "audio"), ("ledw", "LED / track output"), ("neg", "battery −")]
for i, (cls, label) in enumerate(leg):
    cx = 954 + (i // 5) * 158
    cy = 36 + (i % 5) * 20
    wire(cls, [(cx, cy), (cx + 26, cy)])
    note(cx + 34, cy + 4, label)
gnd(1112, 128)
note(1126, 144, "ground (battery −)")

svg = "\n".join(out)
figure = f'''<figure class="wd">
  <div class="scroll"><svg viewBox="0 0 1260 1850" role="img" aria-label="Wiring diagram for main controller v3.0 and expansion board v2.0: battery through fuse, key isolator and contactor to the SyRen 25 and motor; the 24 volt supply from before the contactor goes through a 7.5 A fuse to the main board's 24 V input, which feeds two lamp fuses and, through a 5 A fuse, the board's 24 V output to a 24 to 12 volt converter; the converter feeds the board's 12 V input, which splits into a 1 A fuse for the main board and a 5 A fuse for the expansion board; the main board makes its own 5 V for the level shifter and the RC receiver; the Nano ESP32 drives SyRen 1 and an optional SyRen 2 through a 74AHCT125 on D8 and D12, reads battery volts and amps from an INA228, counts wheel pulses on D6, reads two DS18B20 probes on D9 and A3, dims two LDD-350L lamp drivers on D2 and D3, reads the e-stop on D10, switches a relay on D7, reads an RC receiver on D0 with telemetry out on A1, and sends DCC on A6 and A7 through the level shifter to a DCC output header and an on-board DRV8871 driver that feeds the track terminals; the expansion board takes 12 V and I2C through the edge connector, filters the 12 V, and its Nano drives a PCM5102A DAC with a line-out jack, reads a microSD card, dims four more LED drivers fed from their own LED supply input, and reads four optocoupled DCC decoder function inputs on A0 to A3.">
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
.wd .neg{stroke:currentColor;stroke-width:5}
.wd .v24t{stroke:#d7262e}
.wd .v12{stroke:#e8890c}.wd .dot.v12{fill:#e8890c}
.wd .v5{stroke:#8e44ad}
.wd .v33{stroke:#d6338a}.wd .dot.v33{fill:#d6338a}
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
