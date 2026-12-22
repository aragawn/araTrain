"""
Generate the araTrain controller carrier board as a KiCad 8 project:
schematic (net labels), symbol + footprint libraries, placed PCB with nets,
BOM and a preview SVG. Through-hole parts, plug-in modules.
"""
import os, uuid, json, math

OUT = "/home/claude/pcb/araTrain_Controller"
PROJ = "araTrain_Controller"
os.makedirs(OUT + "/araTrain.pretty", exist_ok=True)

def U():
    return str(uuid.uuid4())

# ---------------------------------------------------------------- footprints
# Each footprint: pads [(num, x, y, shape, (w,h), drill)], silk [(x1,y1,x2,y2)], courtyard (x1,y1,x2,y2), fab text
def fp_r_axial():
    return dict(name="R_Axial_P10.16mm", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 10.16, 0, "circle", (1.6, 1.6), 0.8)],
                silk=[(2.2, -1.0, 7.96, -1.0), (2.2, 1.0, 7.96, 1.0), (2.2, -1.0, 2.2, 1.0), (7.96, -1.0, 7.96, 1.0)],
                crt=(-1.1, -1.4, 11.26, 1.4))

def fp_axial762(name, diode=False, along_y=False):
    # axial part lying flat, 7.62 mm pitch (1/4 W resistor or DO-35 diode). Pad 1 square (the cathode for a diode).
    if diode:
        body = [(1.81, -0.9, 5.81, -0.9), (1.81, 0.9, 5.81, 0.9), (1.81, -0.9, 1.81, 0.9), (5.81, -0.9, 5.81, 0.9),
                (2.3, -0.9, 2.3, 0.9), (2.5, -0.9, 2.5, 0.9)]
    else:
        body = [(1.6, -1.0, 6.02, -1.0), (1.6, 1.0, 6.02, 1.0), (1.6, -1.0, 1.6, 1.0), (6.02, -1.0, 6.02, 1.0)]
    pads = [("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 7.62, 0, "circle", (1.6, 1.6), 0.8)]
    crt = (-1.1, -1.4, 8.72, 1.4)
    if along_y:
        pads = [(n, y, x, sh, sz, d) for (n, x, y, sh, sz, d) in pads]
        body = [(y1, x1, y2, x2) for (x1, y1, x2, y2) in body]
        crt = (-1.4, -1.1, 1.4, 8.72)
    return dict(name=name, pads=pads, silk=body, crt=crt)

def fp_d_do35():
    # DO-35 diode lying flat, 10.16 mm pitch; pad 1 (square) = cathode, band drawn at that end
    return dict(name="D_DO-35_P10.16mm", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 10.16, 0, "circle", (1.6, 1.6), 0.8)],
                silk=[(3.0, -0.9, 7.16, -0.9), (3.0, 0.9, 7.16, 0.9), (3.0, -0.9, 3.0, 0.9), (7.16, -0.9, 7.16, 0.9),
                      (3.6, -0.9, 3.6, 0.9), (3.8, -0.9, 3.8, 0.9)],
                crt=(-1.1, -1.4, 11.26, 1.4))

def fp_c_disc():
    return dict(name="C_Disc_P5.08mm", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 5.08, 0, "circle", (1.6, 1.6), 0.8)],
                silk=[(-0.6, -1.6, 5.68, -1.6), (-0.6, 1.6, 5.68, 1.6)], crt=(-1.1, -1.9, 6.18, 1.9))

def fp_to92():
    # pad 1 = emitter/source, 2 = base/gate, 3 = collector/drain (2N3904 EBC or 2N7000 SGD, flat face to the front)
    return dict(name="TO-92_Inline_Wide", pads=[("1", 0, 0, "rect", (1.5, 1.5), 0.8), ("2", 2.54, 0, "circle", (1.5, 1.5), 0.8),
                ("3", 5.08, 0, "circle", (1.5, 1.5), 0.8)],
                silk=[(-1.2, 1.6, 6.28, 1.6)], arc=True, crt=(-1.4, -3.4, 6.48, 2.1))

def fp_dip14():
    pads = []
    for i in range(7):
        pads.append((str(i + 1), 0, i * 2.54, "rect" if i == 0 else "circle", (1.6, 1.6), 0.8))
        pads.append((str(14 - i), 7.62, i * 2.54, "circle", (1.6, 1.6), 0.8))
    return dict(name="DIP-14_W7.62mm_Socket", pads=pads,
                silk=[(1.3, -1.4, 6.32, -1.4), (1.3, 16.64, 6.32, 16.64), (1.3, -1.4, 1.3, 16.64), (6.32, -1.4, 6.32, 16.64)],
                notch=(3.81, -1.4), crt=(-1.3, -1.9, 8.92, 17.14))

def fp_nano():
    pads = []
    for i in range(15):
        pads.append((str(i + 1), 0, i * 2.54, "rect" if i == 0 else "circle", (1.7, 1.7), 1.0))
        pads.append((str(16 + i), 15.24, i * 2.54, "circle", (1.7, 1.7), 1.0))
    x1, x2, y1, y2 = -1.38, 16.62, -4.72, 40.28          # 18 x 45 mm board outline, USB at the top
    return dict(name="Arduino_Nano_ESP32_Socket", pads=pads,
                silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2),
                      (4.12, y1, 4.12, y1 + 3.5), (11.12, y1, 11.12, y1 + 3.5), (4.12, y1 + 3.5, 11.12, y1 + 3.5)],
                crt=(x1 - 0.5, y1 - 0.5, x2 + 0.5, y2 + 0.5))

def fp_ldd():
    # Mean Well LDD-L pin style, TOP view (datasheet drawing is a bottom view, so it is mirrored here).
    # Bottom view: pins 1,3,4 in the top row (1 at left), 6 and 5 in the bottom row; rows 17.78 mm apart.
    pads = [("4", 0, 0, "circle", (1.6, 1.6), 0.9), ("3", 2.54, 0, "circle", (1.6, 1.6), 0.9),
            ("1", 7.62, 0, "rect", (1.6, 1.6), 0.9), ("5", 0, 17.78, "circle", (1.6, 1.6), 0.9),
            ("6", 7.62, 17.78, "circle", (1.6, 1.6), 0.9)]
    x1, x2, y1, y2 = -1.14, 8.76, -2.41, 20.19              # 9.9 x 22.6 mm body
    return dict(name="MeanWell_LDD-L_Pin", pads=pads,
                silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)],
                crt=(x1 - 0.5, y1 - 0.5, x2 + 0.5, y2 + 0.5))

def fp_tb(n, direction):
    # 5.0 mm screw terminal. direction = side the wire enters from (board edge side): "up", "down", "right"
    pads = []
    for i in range(n):
        if direction in ("right", "left"):
            pads.append((str(i + 1), 0, i * 5.0, "rect" if i == 0 else "circle", (2.6, 2.6), 1.3))
        else:
            pads.append((str(i + 1), i * 5.0, 0, "rect" if i == 0 else "circle", (2.6, 2.6), 1.3))
    L = (n - 1) * 5.0
    if direction == "right":
        box = (-3.6, -2.6, 6.6, L + 2.6)
    elif direction == "left":
        box = (-6.6, -2.6, 3.6, L + 2.6)
    elif direction == "down":
        box = (-2.6, -3.6, L + 2.6, 6.6)
    else:
        box = (-2.6, -6.6, L + 2.6, 3.6)
    x1, y1, x2, y2 = box
    return dict(name=f"TerminalBlock_1x{n:02d}_P5.00mm_{direction.capitalize()}", pads=pads,
                silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)],
                crt=(x1 - 0.4, y1 - 0.4, x2 + 0.4, y2 + 0.4))

def fp_header4():
    pads = [(str(i + 1), i * 2.54, 0, "rect" if i == 0 else "circle", (1.7, 1.7), 1.0) for i in range(4)]
    return dict(name="PinHeader_1x04_P2.54mm", pads=pads,
                silk=[(-1.33, -1.33, 8.95, -1.33), (-1.33, 1.33, 8.95, 1.33), (-1.33, -1.33, -1.33, 1.33), (8.95, -1.33, 8.95, 1.33)],
                crt=(-1.8, -1.8, 9.42, 1.8))

def fp_header4_col():
    # the same 4-way 2.54 mm header, standing in a column (pins along y)
    pads = [(str(i + 1), 0, i * 2.54, "rect" if i == 0 else "circle", (1.7, 1.7), 1.0) for i in range(4)]
    return dict(name="PinHeader_1x04_P2.54mm_Column", pads=pads,
                silk=[(-1.33, -1.33, 1.33, -1.33), (-1.33, 8.95, 1.33, 8.95), (-1.33, -1.33, -1.33, 8.95), (1.33, -1.33, 1.33, 8.95)],
                crt=(-1.8, -1.8, 1.8, 9.42))

def fp_fuse_tr5():
    # TR5/TE5 radial fuse in a Littelfuse 560-series socket: 5.08 mm pitch, about 10 mm round body
    return dict(name="Fuse_TR5_Socket_P5.08mm", pads=[("1", -2.54, 0, "rect", (1.8, 1.8), 1.0), ("2", 2.54, 0, "circle", (1.8, 1.8), 1.0)],
                silk=[], circle=5.1, crt=(-5.3, -5.3, 5.3, 5.3))

def fp_jst_xh4():
    # JST XH B4B-XH-A, through-hole, top entry, 2.50 mm pitch; cable enters from the +y side (towards the board edge)
    pads = [(str(i + 1), i * 2.5, 0, "rect" if i == 0 else "oval", (1.7, 2.0), 1.0) for i in range(4)]
    x1, y1, x2, y2 = -2.45, -2.35, 9.95, 3.4
    return dict(name="JST_XH_B4B-XH-A_1x04_P2.50mm", pads=pads,
                silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2),
                      (x1 + 0.5, y2 - 0.6, x2 - 0.5, y2 - 0.6)],
                crt=(x1 - 0.5, y1 - 0.5, x2 + 0.5, y2 + 0.5))

def fp_fuse_atm():
    # Keystone 3568 vertical-entry mini blade (ATM) fuse holder, from the Keystone drawing:
    # 4 holes 1.60 mm dia, 9.9 mm between the two clips, 3.40 mm between the two pins of a clip,
    # body 16.00 x 6.73 mm. Drawn standing upright: clip 1 (pins "1") at the top, clip 2 (pins "2") below.
    pads = [("1", 0, 0, "rect", (2.4, 2.4), 1.6), ("1", 3.4, 0, "circle", (2.4, 2.4), 1.6),
            ("2", 0, 9.9, "circle", (2.4, 2.4), 1.6), ("2", 3.4, 9.9, "circle", (2.4, 2.4), 1.6)]
    x1, x2, y1, y2 = 1.7 - 3.365, 1.7 + 3.365, 4.95 - 8.0, 4.95 + 8.0
    return dict(name="Fuseholder_Mini_Blade_Keystone_3568", pads=pads,
                silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)],
                crt=(x1 - 0.25, y1 - 0.25, x2 + 0.25, y2 + 0.25))     # 0.25 mm courtyard, so two fit side by side

def fp_fuse_atm_h():
    # the same Keystone 3568, lying along the board: clip 1 (pins "1") on the left, clip 2 on the right
    pads = [("1", 0, 0, "rect", (2.4, 2.4), 1.6), ("1", 0, 3.4, "circle", (2.4, 2.4), 1.6),
            ("2", 9.9, 0, "circle", (2.4, 2.4), 1.6), ("2", 9.9, 3.4, "circle", (2.4, 2.4), 1.6)]
    x1, x2, y1, y2 = 4.95 - 8.0, 4.95 + 8.0, 1.7 - 3.365, 1.7 + 3.365
    return dict(name="Fuseholder_Mini_Blade_Keystone_3568_Horizontal", pads=pads,
                silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)],
                crt=(x1 - 0.5, y1 - 0.5, x2 + 0.5, y2 + 0.5))

def fp_ra_male(n):
    # 2.54 mm right-angle male header, pins along y, pins pointing +x past the board edge.
    # Plastic body 1.5..4.04 mm from the pad row, pins reach 10.16 mm (KiCad's standard geometry).
    pads = [(str(i + 1), 0, i * 2.54, "rect" if i == 0 else "oval", (1.7, 1.7), 1.0) for i in range(n)]
    L = (n - 1) * 2.54
    return dict(name=f"PinHeader_1x{n:02d}_P2.54mm_Horizontal", pads=pads,
                silk=[(1.5, -1.33, 3.9, -1.33), (1.5, L + 1.33, 3.9, L + 1.33), (1.5, -1.33, 1.5, L + 1.33)],   # open side = board edge
                crt=(-1.2, -1.8, 10.66, L + 1.8))

def fp_ra_female(n):
    # 2.54 mm right-angle female socket, pins along y, opening facing -x at the board edge.
    # Body 1.26..9.76 mm from the pad row (KiCad's standard geometry, 8.5 mm deep).
    pads = [(str(i + 1), 0, i * 2.54, "rect" if i == 0 else "oval", (1.7, 1.7), 1.0) for i in range(n)]
    L = (n - 1) * 2.54
    return dict(name=f"PinSocket_1x{n:02d}_P2.54mm_Horizontal", pads=pads,
                silk=[(-9.76, -1.33, -1.26, -1.33), (-9.76, L + 1.33, -1.26, L + 1.33), (-9.76, -1.33, -9.76, L + 1.33), (-1.26, -1.33, -1.26, L + 1.33)],
                crt=(-10.26, -1.8, 1.2, L + 1.8))

def fp_relay_g5v2():
    # Omron G5V-2 DPDT signal relay, TOP view. DIP-16 grid (2.54 mm pitch, rows 7.62 mm apart), 8 pins fitted:
    # 1, 4, 6, 8 along the top row, 16, 13, 11, 9 along the bottom row. Coil 1-16, COM 4/13, NC 6/11, NO 8/9.
    pos = {1: (0, 0), 4: (7.62, 0), 6: (12.7, 0), 8: (17.78, 0), 16: (0, 7.62), 13: (7.62, 7.62), 11: (12.7, 7.62), 9: (17.78, 7.62)}
    # v2.2: coil end (pins 1/16) on the left, facing the driver transistor and diode
    pads = [(str(n), x, y, "rect" if n == 1 else "circle", (1.6, 1.6), 1.0) for n, (x, y) in pos.items()]
    x1, x2, y1, y2 = 8.89 - 10.25, 8.89 + 10.25, 3.81 - 5.05, 3.81 + 5.05      # 20.5 x 10.1 mm body
    return dict(name="Relay_DPDT_Omron_G5V-2", pads=pads,
                silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)],
                crt=(x1 - 0.25, y1 - 0.25, x2 + 0.25, y2 + 0.25))

def fp_axial_vertical(name):
    # axial part standing on end, 5.08 mm pitch: body over pad 1 (the cathode for a diode), lead folded down to pad 2
    return dict(name=name, pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 0, 5.08, "circle", (1.6, 1.6), 0.8)],
                silk=[(0, 1.45, 0, 4.1)], circle=1.4, crt=(-1.75, -1.75, 1.75, 6.18))

def fp_r_standing():
    # 1/4 W resistor standing on end, 5.08 mm pitch: body (circle) over pad 1, lead folded down to pad 2.
    # Tight courtyard so it fits the 3.5 mm gap between the left-edge terminals and the lamp-driver box.
    return dict(name="R_Axial_P5.08mm_Standing", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 0, 5.08, "circle", (1.6, 1.6), 0.8)],
                silk=[], circle=1.4, crt=(-1.5, -1.5, 1.5, 5.98))

def fp_r_flat_y():
    # 1/4 W resistor lying flat, running along the board's Y axis, 10.16 mm pitch (body 6.3 x 2.5 mm)
    silk = [(-1.25, 1.93, 1.25, 1.93), (1.25, 1.93, 1.25, 8.23), (1.25, 8.23, -1.25, 8.23), (-1.25, 8.23, -1.25, 1.93)]
    return dict(name="R_Axial_P10.16mm_AlongY", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 0, 10.16, "circle", (1.6, 1.6), 0.8)],
                silk=silk, circle=None, crt=(-1.4, -1.1, 1.4, 11.26))

def fp_d_standing():
    # DO-35 diode standing on end, 5.08 mm pitch, leads along X: body (circle) over pad 1 (square, cathode), band down
    return dict(name="D_DO-35_P5.08mm_Standing", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 5.08, 0, "circle", (1.6, 1.6), 0.8)],
                silk=[], circle=1.4, crt=(-1.5, -1.5, 6.58, 1.5))

def fp_hole():
    return dict(name="MountingHole_3.2mm_M3", pads=[("", 0, 0, "npth", (3.2, 3.2), 3.2)], silk=[], circle=3.0, crt=(-3.5, -3.5, 3.5, 3.5))

FP = {f["name"]: f for f in [fp_r_axial(), fp_c_disc(), fp_to92(), fp_dip14(), fp_nano(), fp_ldd(),
                              fp_tb(2, "down"), fp_tb(3, "down"), fp_tb(3, "up"), fp_tb(2, "up"), fp_tb(2, "right"), fp_tb(2, "left"), fp_tb(3, "left"), fp_ra_male(8), fp_ra_female(8),
                              fp_header4(), fp_header4_col(), fp_hole(), fp_relay_g5v2(), fp_d_do35(), fp_fuse_tr5(), fp_fuse_atm(), fp_fuse_atm_h(), fp_r_standing(), fp_r_flat_y(), fp_d_standing(), fp_axial762("R_Axial_P7.62mm_AlongY", along_y=True)]}

# ---------------------------------------------------------------- symbols
# pins: (number, name, x, y, angle)  angle = direction the pin points from its connection end toward the body
def sym_2pin(name, ref):
    return dict(name=name, ref=ref, pins=[("1", "~", 0, 3.81, 270), ("2", "~", 0, -3.81, 90)], box=(-1.016, -2.54, 1.016, 2.54))

def sym_conn(n):
    pins = [(str(i + 1), f"Pin_{i + 1}", -5.08, 2.54 * ((n - 1) / 2 - i), 0) for i in range(n)]
    h = 1.27 * n + 1.27
    return dict(name=f"Conn_01x{n:02d}", ref="J", pins=pins, box=(-2.54, -h, 1.27, h))

def sym_nano():
    left = ["D13", "3V3", "B0", "A0", "A1", "A2", "A3", "A4/SDA", "A5/SCL", "A6", "A7", "VBUS", "B1", "GND", "VIN"]
    right = ["D12", "D11", "D10", "D9", "D8", "D7", "D6", "D5", "D4", "D3", "D2", "GND", "RST", "D0/RX", "D1/TX"]
    pins = []
    for i, nm in enumerate(left):
        pins.append((str(i + 1), nm, -15.24, 17.78 - 2.54 * i, 0))
    for i, nm in enumerate(right):
        pins.append((str(16 + i), nm, 15.24, 17.78 - 2.54 * i, 180))
    return dict(name="Arduino_Nano_ESP32", ref="A", pins=pins, box=(-10.16, -20.32, 10.16, 20.32))

def sym_ahct125():
    names = {1: "1OE", 2: "1A", 3: "1Y", 4: "2OE", 5: "2A", 6: "2Y", 7: "GND", 8: "3Y", 9: "3A", 10: "3OE", 11: "4Y", 12: "4A", 13: "4OE", 14: "VCC"}
    pins = []
    for i in range(7):
        pins.append((str(i + 1), names[i + 1], -12.7, 7.62 - 2.54 * i, 0))
        pins.append((str(14 - i), names[14 - i], 12.7, 7.62 - 2.54 * i, 180))
    return dict(name="74AHCT125", ref="U", pins=pins, box=(-7.62, -10.16, 7.62, 10.16))

def sym_ldd():
    pins = [("1", "+Vin", -12.7, 2.54, 0), ("3", "DIM", -12.7, 0, 0), ("4", "-Vin", -12.7, -2.54, 0),
            ("6", "+Vout", 12.7, 1.27, 180), ("5", "-Vout", 12.7, -1.27, 180)]
    return dict(name="LDD-L", ref="U", pins=pins, box=(-7.62, -5.08, 7.62, 5.08))

def sym_npn():
    pins = [("1", "E", 2.54, -5.08, 90), ("2", "B", -5.08, 0, 0), ("3", "C", 2.54, 5.08, 270)]
    return dict(name="Q_NPN_EBC", ref="Q", pins=pins, box=(-2.54, -2.54, 2.54, 2.54))

def sym_relay():
    pins = [("1", "COIL+", -10.16, 5.08, 0), ("16", "COIL-", -10.16, -5.08, 0),
            ("4", "COM1", 10.16, 7.62, 180), ("8", "NO1", 10.16, 5.08, 180), ("6", "NC1", 10.16, 2.54, 180),
            ("13", "COM2", 10.16, -2.54, 180), ("9", "NO2", 10.16, -5.08, 180), ("11", "NC2", 10.16, -7.62, 180)]
    return dict(name="Relay_DPDT", ref="K", pins=pins, box=(-7.62, -10.16, 7.62, 10.16))

SYM = {s["name"]: s for s in [sym_relay(), sym_2pin("D", "D"), sym_conn(6), sym_2pin("R", "R"), sym_2pin("C", "C"), sym_2pin("Fuse", "F"), sym_conn(2), sym_conn(3), sym_conn(4), sym_conn(8),
                               sym_nano(), sym_ahct125(), sym_ldd(), sym_npn()]}

# ---------------------------------------------------------------- the design
# parts: ref, symbol, value, footprint, pcb (x,y) board-local mm, schematic (x,y), {pin: net}
P = []
def part(ref, sym, val, fp, pcb, sch, nets, descr=""):
    P.append(dict(ref=ref, sym=sym, val=val, fp=fp, pcb=pcb, sch=sch, nets=nets, uuid=U(), descr=descr))

nano_nets = {"2": "+3V3", "8": "SDA", "9": "SCL", "14": "GND", "15": "+12V",
             "17": "TEMP2", "18": "ESTOP", "19": "TEMP1", "20": "SYREN_TX", "21": "RELAY1_DRV", "22": "HALL", "23": "LAMP_A2_PWM", "24": "LAMP_A1_PWM",
             "25": "LAMP_R_PWM", "26": "LAMP_F_PWM", "27": "GND"}
part("A1", "Arduino_Nano_ESP32", "Arduino Nano ESP32", "Arduino_Nano_ESP32_Socket", (12, 9), (60.96, 76.2), nano_nets,
     "Plugs into 2 x 15-way female headers")
part("U1", "74AHCT125", "74AHCT125 (DIP-14)", "DIP-14_W7.62mm_Socket", (6, 58.5), (152.4, 76.2),
     {"1": "GND", "2": "SYREN_TX", "3": "SYREN_S1", "4": "GND", "5": "SYREN_TX", "6": "SYREN2_S1", "7": "GND",
      "9": "GND", "10": "+5V_SYREN", "12": "GND", "13": "+5V_SYREN", "14": "+5V_SYREN"},
     "Level shifter: gate 1 SyRen 1, gate 2 SyRen 2")
CH = [("F", "Front", 35, 36), ("R", "Rear", 48, 49), ("A1", "Aux 1", 61, 62), ("A2", "Aux 2", 74, 75)]
PWM = {"F": "LAMP_F_PWM", "R": "LAMP_R_PWM", "A1": "LAMP_A1_PWM", "A2": "LAMP_A2_PWM"}
for k, (c, name, lx, qx) in enumerate(CH):
    sy = 63.5 + 25.4 * k
    part(f"F{1 + k}", "Fuse", "T500mA TR5", "Fuse_TR5_Socket_P5.08mm", (lx + 3.81, 21.3), (297.18, sy),
         {"1": "+24V_IN", "2": f"+24V_{c}"}, f"{name} driver fuse, 500 mA time-lag TR5")
    part(f"U{2 + k}", "LDD-L", "LDD-350L", "MeanWell_LDD-L_Pin", (lx, 33.5), (330.2, sy),
         {"1": f"+24V_{c}", "3": f"DIM_{c}", "4": "GND", "6": f"LED_{c}+", "5": f"LED_{c}-"}, f"{name} lamp driver")
    row, col = divmod(k, 2)
    sx = 190.5 + 38.1 * col
    syq = 147.32 + 25.4 * row
    part(f"Q{1 + k}", "Q_NPN_EBC", "2N3904", "TO-92_Inline_Wide", (lx + 1.27, 58.4), (sx + 25.4, syq),
         {"1": "GND", "2": f"BASE_{c}", "3": f"DIM_{c}"}, f"{name} DIM switch")
    part(f"R{5 + k}", "R", "4.7k", "R_Axial_P10.16mm", (lx - 1.27, 63.3), (sx, syq), {"1": PWM[c], "2": f"BASE_{c}"}, f"{name} base resistor")
    part(f"R{9 + k}", "R", "100k", "R_Axial_P10.16mm", (lx - 1.27, 68.3), (sx + 12.7, syq), {"1": f"BASE_{c}", "2": "GND"}, f"{name} base pull-down")
part("R1", "R", "10k", "R_Axial_P10.16mm", (18, 63.5), (124.46, 147.32), {"1": "+3V3", "2": "SYREN_TX"}, "D8 idle pull-up")
part("R2", "R", "10k", "R_Axial_P10.16mm", (33, 73.5), (60.96, 147.32), {"1": "+3V3", "2": "HALL"}, "Hall sensor pull-up")
part("R3", "R", "4.7k", "R_Axial_P10.16mm", (18, 68.5), (78.74, 147.32), {"1": "+3V3", "2": "SDA"}, "I2C pull-up")
part("R4", "R", "4.7k", "R_Axial_P10.16mm", (18, 73.5), (91.44, 147.32), {"1": "+3V3", "2": "SCL"}, "I2C pull-up")
part("C1", "C", "100nF", "C_Disc_P5.08mm", (18, 58.5), (137.16, 147.32), {"1": "+5V_SYREN", "2": "GND"}, "74AHCT125 decoupling")
part("C2", "C", "1nF", "C_Disc_P5.08mm", (46.5, 73.5), (73.66, 160.02), {"1": "HALL", "2": "GND"}, "Hall line filter")
part("C3", "C", "100nF", "C_Disc_P5.08mm", (12, 52.6), (48.26, 147.32), {"1": "+12V", "2": "GND"}, "12 V input decoupling")
part("J6", "Conn_01x02", "E-STOP", "TerminalBlock_1x02_P5.00mm_Down", (24, 92), (60.96, 203.2), {"1": "ESTOP", "2": "GND"}, "E-stop NC contact 2")
part("J7", "Conn_01x03", "WHEEL SENSOR", "TerminalBlock_1x03_P5.00mm_Down", (37, 92), (91.44, 203.2), {"1": "+12V_HALL", "2": "GND", "3": "HALL"}, "A3144E: VCC, GND, OUT")
part("J3", "Conn_01x03", "SYREN", "TerminalBlock_1x03_P5.00mm_Up", (33.9, 8), (124.46, 203.2), {"1": "SYREN_S1", "2": "GND", "3": "+5V_SYREN"}, "SyRen 1: S1, 0V, 5V")
part("J10", "Conn_01x02", "SYREN 2", "TerminalBlock_1x02_P5.00mm_Up", (53.1, 8), (322.58, 203.2), {"1": "SYREN2_S1", "2": "GND"}, "Optional SyRen 2 (address 129): S1, 0V")
part("J15", "Conn_01x02", "12V IN", "TerminalBlock_1x02_P5.00mm_Up", (81.5, 8), (322.58, 233.68), {"1": "+12V_IN", "2": "GND"}, "From 24->12 V converter")
part("F7", "Fuse", "2A ATM", "Fuseholder_Mini_Blade_Keystone_3568", (86, 16.4), (365.76, 63.5), {"1": "+12V_IN", "2": "+12V"}, "Main-board 12 V fuse: Nano, wheel sensor (F6), relay coil")
part("F5", "Fuse", "5A ATM", "Fuseholder_Mini_Blade_Keystone_3568", (5, 79.5), (365.76, 88.9), {"1": "+12V_IN", "2": "+12V_OUT"},
     "Sound fuse, fed straight from 12V IN: sound board and amplifier through J16")
part("F6", "Fuse", "1A ATM", "Fuseholder_Mini_Blade_Keystone_3568_Horizontal", (33, 79.5), (365.76, 114.3), {"1": "+12V", "2": "+12V_HALL"}, "Wheel sensor supply fuse")
part("J2", "Conn_01x02", "24V LAMPS", "TerminalBlock_1x02_P5.00mm_Up", (67.3, 8), (157.48, 203.2), {"1": "+24V_IN", "2": "GND"}, "24 V via 2 A fuse")
for k, (c, name, lx, qx) in enumerate(CH):
    ref = ["J4", "J5", "J11", "J12"][k]
    part(ref, "Conn_01x02", f"{name.upper()} LEDS", "TerminalBlock_1x02_P5.00mm_Right", (92, 34 + 14 * k),
         (190.5 + 33.02 * k if k < 2 else 355.6 + 33.02 * (k - 2), 203.2), {"1": f"LED_{c}+", "2": f"LED_{c}-"}, "Floating LED loop")
part("J9", "Conn_01x04", "INA228", "PinHeader_1x04_P2.54mm", (55, 79), (289.56, 203.2), {"1": "GND", "2": "+3V3_INA", "3": "SDA", "4": "SCL"}, "To INA228 breakout (3V3 through R21, 100 R)")
for i, (x, y) in enumerate([(4, 4), (96, 4), (4, 96), (96, 96)]):
    part(f"H{i + 1}", None, "M3", "MountingHole_3.2mm_M3", (x, y), None, {}, "Mounting hole")

BOARD_W, BOARD_H = 100.0, 100.0

# ---- v2.0: mirror the layout left-to-right (Nano on the right, LED terminals on the left edge) ----
MIRROR = True
if MIRROR:
    for p in P:
        old = FP[p["fp"]]
        new_name = p["fp"].replace("_Right", "_Left")
        new = FP[new_name]
        x, y = p["pcb"]
        new_x1 = BOARD_W - (x + old["crt"][2])
        p["fp"] = new_name
        p["pcb"] = (round(new_x1 - new["crt"][0], 3), y)

# J16: right-angle header on the right edge, plugs into the sound board's socket
part("J16", "Conn_01x08", "TO SOUND BOARD", "PinHeader_1x08_P2.54mm_Horizontal", (BOARD_W - 4.04, 20), (355.6, 233.68),
     {"1": "GND", "2": "GND", "3": "+12V_OUT", "4": "+12V_OUT", "5": "SDA", "6": "GND", "7": "SCL", "8": "GND"},
     "Right-angle header; pins overhang the board edge by 6.1 mm")
# v2.1: G5V-2 DC12 relay where the sound-cable headers were, INA228 connectors moved right
for p in P:
    if p["ref"] == "J9":                # right edge, under J16, next to the Nano's A4/A5
        p["fp"] = "PinHeader_1x04_P2.54mm_Column"
        p["pcb"] = (BOARD_W - 4.04, 45.6)
for p in P:                             # 12 V fuses side by side under J15: F7 (main) at the left edge, F5 (sound) to its right
    if p["ref"] == "F7":
        p["pcb"] = (2.45, 15.8)
    if p["ref"] == "F5":
        p["pcb"] = (10.3, 15.8)
part("K1", "Relay_DPDT", "G5V-2 DC12", "Relay_DPDT_Omron_G5V-2", (16.5, 78.35), (124.46, 266.7),
     {"1": "+12V", "16": "RELAY1_COIL", "4": "RLY1_COM", "13": "RLY1_COM", "8": "RLY1_NO", "9": "RLY1_NO", "6": "RLY1_NC", "11": "RLY1_NC"},
     "Relay: 12 V coil (41.7 mA). Both poles in parallel = one SPDT output, 2 A at 30 V DC")
part("Q5", "Q_NPN_EBC", "2N3904", "TO-92_Inline_Wide", (16.2, 73.7), (76.2, 266.7), {"1": "GND", "2": "RELAY1_BASE", "3": "RELAY1_COIL"}, "Relay coil driver")
part("R13", "R", "1k", "R_Axial_P10.16mm", (28.0, 73.7), (45.72, 266.7), {"1": "RELAY1_BASE", "2": "RELAY1_DRV"}, "Relay base resistor (D7)")
part("D1", "D", "1N4148", "D_DO-35_P10.16mm", (37.8, 78.6), (99.06, 266.7), {"1": "+12V", "2": "RELAY1_COIL"}, "Relay coil flyback diode, cathode to +12V")
part("R14", "R", "100k", "R_Axial_P10.16mm", (37.8, 82.4), (60.96, 279.4), {"1": "RELAY1_BASE", "2": "GND"}, "Keeps the relay off while the Nano boots")
part("J17", "Conn_01x03", "RELAY", "TerminalBlock_1x03_P5.00mm_Down", (20.39, 92), (162.56, 266.7),
     {"1": "RLY1_COM", "2": "RLY1_NO", "3": "RLY1_NC"}, "Relay contacts, 2 A max")
# v2.2: a fused 24 V output for the 24 -> 12 V converter (F8 + J18, fed from J2), LED terminals moved
# along the bottom edge next to J17, E-stop and wheel sensor moved to the left edge above H4
# bottom edge, evenly spaced between J7 and H3: E-STOP, AUX 2, AUX 1, REAR, FRONT, RELAY
LED_DY = 6.0
LED_PARTS = {f"F{i}" for i in range(1, 5)} | {f"U{i}" for i in range(2, 6)} | {f"Q{i}" for i in range(1, 5)} | {f"R{i}" for i in range(5, 13)}
BOTTOM = {"J6": 28.2, "J12": 28.2, "J11": 40.9, "J5": 53.6, "J4": 66.3, "J17": 79.0}
for p in P:
    if p["ref"] in BOTTOM:
        if p["ref"] != "J17":
            p["fp"] = "TerminalBlock_1x02_P5.00mm_Down"     # J6 joins the bottom row too
        p["pcb"] = (BOTTOM[p["ref"]], 92)
    # left edge under the fuse block: SYREN 2, SYREN 1, WHEEL SENSOR (labels inside the blocks)
    elif p["ref"] == "J10":
        p["fp"], p["pcb"] = "TerminalBlock_1x02_P5.00mm_Left", (8, 32.2)
    elif p["ref"] == "J3":
        p["fp"], p["pcb"] = "TerminalBlock_1x03_P5.00mm_Left", (8, 15.6)
    elif p["ref"] == "J7":
        p["fp"], p["pcb"] = "TerminalBlock_1x03_P5.00mm_Left", (8, 77.0)
    # top edge, right of the fuse block: 12V IN beside F7/F5, 24V OUT, 24V IN
    elif p["ref"] == "J15":                     # top edge, right to left: 12V IN, 24V OUT, 24V IN
        p["fp"], p["pcb"] = "TerminalBlock_1x02_P5.00mm_Up", (56.5, 8)
    elif p["ref"] in LED_PARTS:                 # lamp drivers pushed down to make room for F7 and F8 under the top terminals;
        dy = LED_DY if p["ref"].startswith("F") else LED_DY - 0.8   # drivers, transistors and resistors: R5-R8 level with R3, R9-R12 with R4
        p["pcb"] = (p["pcb"][0], p["pcb"][1] + dy)
    # fuse row under the top terminals: F6 SENSOR, F7 MAIN, F5 SOUND. The holders are non-polar, so F6 and F7 are
    # turned end for end: F7's 12V IN end faces J15 and F5, and F6's input end faces F7's output end.
    elif p["ref"] == "F7":
        p["fp"], p["pcb"], p["val"] = "Fuseholder_Mini_Blade_Keystone_3568_Horizontal", (38.85, 14.665), "1A ATM"
        p["descr"] = "Main-board 12 V fuse, fed straight from 12V IN: Nano VIN, relay coil, wheel sensor (via F6)"
        p["nets"] = {"1": "+12V", "2": "+12V_IN"}
    elif p["ref"] == "F5":
        p["fp"], p["pcb"] = "Fuseholder_Mini_Blade_Keystone_3568_Horizontal", (56.65, 14.665)
    # relay and its driver: right side, below the level shifter, with J17 on the bottom edge under K1
    elif p["ref"] == "K1":
        p["pcb"] = (77.61, 78.39)              # 2 mm in from the right edge, room for the relay outline
    elif p["ref"] == "Q5":                      # right of R13, nearest K1's coil
        p["pcb"] = (58.65, 81.6)              # v2.3: centred under R12 (FRONT pull-down)
    elif p["ref"] == "R13":                     # relay driver: R13 and Q5 in a row, R14 and D1 in the row below
        p["pcb"] = (43.11, 80.6)              # v2.3: under R11, base end (pad 2) nearest Q5
        p["nets"] = {"1": "RELAY1_DRV", "2": "RELAY1_BASE"}
    elif p["ref"] == "D1":
        p["pcb"] = (71.84, 73.5)              # flat, under the I2C pull-ups, in line with them
        p["descr"] = "Relay coil flyback diode, cathode (band, square pad) to +12V"
    # shifter decoupling up beside the 12 V decoupling; the pull-up column moves up one row
    elif p["ref"] == "C1":
        p["pcb"] = (74.0, 52.6)
    elif p["ref"] == "C3":
        p["pcb"] = (84.4, 52.6)              # 1.5 mm right, so C2's pads clear C1's labels
    elif p["ref"] == "R1":
        p["pcb"] = (71.84, 58.5)
    elif p["ref"] == "R3":
        p["pcb"] = (71.84, 63.5)
    elif p["ref"] == "R4":
        p["pcb"] = (71.84, 68.5)
    elif p["ref"] == "R14":
        p["pcb"] = (30.11, 80.6)              # v2.3: under R10, left of R13; base end (pad 2) towards R13 / Q5
        p["nets"] = {"1": "GND", "2": "RELAY1_BASE"}
    elif p["ref"] == "J17":                     # COM, NC, NO: lines up with K1's COM, NC and NO pins above it
        p["nets"] = {"1": "RLY1_COM", "2": "RLY1_NC", "3": "RLY1_NO"}
    # wheel sensor: pull-up and filter beside J7, fuse F6 under F5 (12 V side)
    elif p["ref"] == "R2":                      # C2 nearest J7, then R2 towards the Nano
        p["pcb"] = (16.11, 79.0)              # v2.3: beside J10, level with the 1-Wire pull-up row
        p["nets"] = {"1": "HALL", "2": "+3V3"}  # turned round: the HALL end faces C2 and J7
    elif p["ref"] == "C2":                      # beside R2, on the same row
        p["pcb"] = (19.0, 84.0)               # v2.3: beside J10, under R2 (labels inside the wheel-sensor outline)
    elif p["ref"] == "F6":
        p["fp"], p["pcb"] = "Fuseholder_Mini_Blade_Keystone_3568_Horizontal", (21.05, 14.665)
        p["nets"] = {"1": "+12V_HALL", "2": "+12V"}
    elif p["ref"] == "J2":
        p["val"], p["pcb"] = "24V IN", (11.5, 8)
        p["descr"] = "24 V in from the key isolator via a 7.5 A fuse (16 AWG): lamp fuses F1-F4 and F8"
# F8 on the top edge, between J2 and J18
part("F8", "Fuse", "5A ATM", "Fuseholder_Mini_Blade_Keystone_3568_Horizontal", (25.05, 4.665), (365.76, 139.7), {"1": "+24V_IN", "2": "+24V_OUT"},
     "24 V output fuse, fed from J2: supplies the 24 -> 12 V converter through J18")
part("J18", "Conn_01x02", "24V OUT", "TerminalBlock_1x02_P5.00mm_Up", (43.5, 8), (391.16, 139.7), {"1": "+24V_OUT", "2": "GND"},
     "24 V out to the 24 -> 12 V converter, 5 A max (F8)")
# two DS18B20 temperature probes (motor, battery...), one per 1-Wire bus so each has a fixed channel
part("J19", "Conn_01x03", "TEMP 1", "TerminalBlock_1x03_P5.00mm_Left", (8, 43.8), (391.16, 165.1), {"1": "+3V3_T1", "2": "GND", "3": "TEMP1_IN"},
     "DS18B20 probe 1 (1-Wire on D9): red 3V3, black GND, yellow DQ")
part("J20", "Conn_01x03", "TEMP 2", "TerminalBlock_1x03_P5.00mm_Left", (8, 60.4), (391.16, 190.5), {"1": "+3V3_T2", "2": "GND", "3": "TEMP2_IN"},
     "DS18B20 probe 2 (1-Wire on D11): red 3V3, black GND, yellow DQ")
# 100 R in series with each probe's 3V3 and DQ, standing in the gap beside the terminals: a shorted or damaged probe
# cable can't pull down the Nano's 3.3 V rail (about 33 mA at most) or put stray voltage straight onto D9 / D11
for _k, (_ref, _net_t, _net_b, _y, _what) in enumerate((("R17", "+3V3_T1", "+3V3", 43.8, "TEMP 1 supply"), ("R18", "TEMP1_IN", "TEMP1", 53.8, "TEMP 1 data"),
                                                       ("R19", "+3V3_T2", "+3V3", 60.4, "TEMP 2 supply"), ("R20", "TEMP2_IN", "TEMP2", 70.4, "TEMP 2 data"))):
    part(_ref, "R", "100", "R_Axial_P10.16mm", (16.0, _y), (441.96, 165.1 + 12.7 * _k), {"1": _net_t, "2": _net_b},
         f"100 R series protection, {_what} (1/4 W, flat, level with its terminal pin)")
# 100 R in the INA228 header's 3V3, standing on the right edge under J9: a damaged INA228 cable can't pull the Nano's rail down
part("R21", "R", "100", "R_Axial_P10.16mm_AlongY", (97.6, 57.6), (441.96, 215.9), {"1": "+3V3_INA", "2": "+3V3"},
     "100 R series protection, INA228 header 3V3 (1/4 W, flat, along the right edge)")
part("R15", "R", "4.7k", "R_Axial_P10.16mm", (16.0, 48.8), (416.56, 165.1), {"1": "TEMP1", "2": "+3V3"}, "1-Wire pull-up, TEMP 1 (inside the TEMP 1 outline)")
part("R16", "R", "4.7k", "R_Axial_P10.16mm", (16.0, 65.4), (416.56, 190.5), {"1": "TEMP2", "2": "+3V3"}, "1-Wire pull-up, TEMP 2 (inside the TEMP 2 outline)")
AUX2_GONE = {"F4", "U5", "Q4", "R8", "R12", "J12"}
P[:] = [p for p in P if p["ref"] not in AUX2_GONE]
for p in P:
    if p["ref"] == "A1":
        p["nets"].pop("23", None)                # D5 (was LAMP_A2_PWM) now unused
# v2.2: printed references are renumbered by position, left to right, top to bottom, separately for each letter.
# The design keeps its working names (p["ref"]) inside this script; NEWREF maps them to the printed ones.
import re as _re
def _ctr(p):
    c = FP[p["fp"]]["crt"]; x, y = p["pcb"]
    return x + (c[0] + c[2]) / 2, y + (c[1] + c[3]) / 2
NEWREF = {}
for _pre in sorted({_re.match(r"[A-Z]+", p["ref"]).group(0) for p in P}):
    grp = sorted((p for p in P if _re.match(r"[A-Z]+", p["ref"]).group(0) == _pre), key=lambda p: _ctr(p)[1])
    rows, cur, y0 = [], [], None
    for p in grp:                                   # rows: parts whose centres are within 3 mm of the row's first part
        cy = _ctr(p)[1]
        if cur and cy - y0 > 3.0:
            rows.append(cur); cur = []
        if not cur:
            y0 = cy
        cur.append(p)
    rows.append(cur)
    n = 0
    for row in rows:
        for p in sorted(row, key=lambda p: _ctr(p)[0]):
            n += 1; NEWREF[p["ref"]] = f"{_pre}{n}"
import os as _os
if _os.path.exists("/home/claude/pcb/newref_frozen.json"):   # v2.3: numbering frozen while parts are still moving
    _fz = json.load(open("/home/claude/pcb/newref_frozen.json"))
    NEWREF = {p["ref"]: _fz.get(p["ref"], NEWREF[p["ref"]]) for p in P}
REFMAP = sorted(((k, v) for k, v in NEWREF.items() if k != v), key=lambda kv: kv[0])
_PAT = _re.compile(r"\b([A-Z]{1,2})(\d{1,2})(?:([-–])([A-Z]{1,2})?(\d{1,2}))?\b")
def remap_text(t):                      # working names in free text -> printed references (ranges kept as ranges)
    one = lambda r: NEWREF.get(r, r)
    def sub(m):
        pre, a = m.group(1), m.group(2)
        if m.group(3) is None:
            return one(pre + a)
        if m.group(4) and m.group(4) != pre:
            return one(pre + a) + m.group(3) + one(m.group(4) + m.group(5))
        new = sorted(int(one(f"{pre}{i}")[len(pre):]) for i in range(int(a), int(m.group(5)) + 1))
        return f"{pre}{new[0]}{m.group(3)}{pre}{new[-1]}" if new == list(range(new[0], new[-1] + 1)) else ", ".join(f"{pre}{n}" for n in new)
    return _PAT.sub(sub, t)
OX, OY = 50.0, 40.0                     # board origin on the KiCad page

# ---------------------------------------------------------------- nets
NETS = sorted({n for p in P for n in p["nets"].values()})
NETNUM = {n: i + 1 for i, n in enumerate(NETS)}

def q(s):
    return '"' + str(s).replace('"', '\\"') + '"'

def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")

# ---------------------------------------------------------------- footprint s-expr
def fp_body(fpd, netmap=None, indent="  "):
    o = []
    for (x1, y1, x2, y2) in fpd["silk"]:
        o.append(f'{indent}(fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.12) (type solid)) (layer "F.SilkS") (uuid {q(U())}))')
    if fpd.get("arc"):
        o.append(f'{indent}(fp_arc (start -1.2 1.6) (mid 2.54 -2.9) (end 6.28 1.6) (stroke (width 0.12) (type solid)) (layer "F.SilkS") (uuid {q(U())}))')
    if fpd.get("notch"):
        nx, ny = fpd["notch"]
        o.append(f'{indent}(fp_arc (start {f(nx - 1)} {f(ny)}) (mid {f(nx)} {f(ny + 1)}) (end {f(nx + 1)} {f(ny)}) (stroke (width 0.12) (type solid)) (layer "F.SilkS") (uuid {q(U())}))')
    if fpd.get("circle"):
        r = fpd["circle"]
        o.append(f'{indent}(fp_circle (center 0 0) (end {f(r)} 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid {q(U())}))')
    x1, y1, x2, y2 = fpd["crt"]
    o.append(f'{indent}(fp_rect (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid {q(U())}))')
    for (num, x, y, shape, (w, h), drill) in fpd["pads"]:
        if shape == "npth":
            o.append(f'{indent}(pad "" np_thru_hole circle (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) (drill {f(drill)}) (layers "*.Cu" "*.Mask") (uuid {q(U())}))')
            continue
        net = ""
        if netmap is not None and num in netmap:
            n = netmap[num]
            net = f' (net {NETNUM[n]} {q(n)})'
        o.append(f'{indent}(pad {q(num)} thru_hole {shape} (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) (drill {f(drill)}) (layers "*.Cu" "*.Mask") (remove_unused_layers no){net} (uuid {q(U())}))')
    return o

for name, fpd in FP.items():
    lines = [f'(footprint {q(name)}', '  (version 20240108)', '  (generator "aratrain_gen")', '  (generator_version "1.0")',
             '  (layer "F.Cu")', f'  (descr {q(name)})', '  (attr through_hole)',
             f'  (property "Reference" "REF**" (at 0 -3 0) (layer "F.SilkS") (uuid {q(U())}) (effects (font (size 1 1) (thickness 0.15))))',
             f'  (property "Value" {q(name)} (at 0 3 0) (layer "F.Fab") (uuid {q(U())}) (effects (font (size 1 1) (thickness 0.15))))']
    lines += fp_body(fpd)
    lines.append(')')
    open(f"{OUT}/araTrain.pretty/{name}.kicad_mod", "w").write("\n".join(lines) + "\n")

# ---------------------------------------------------------------- PCB
pcb = ['(kicad_pcb', '  (version 20240108)', '  (generator "aratrain_gen")', '  (generator_version "1.0")',
       '  (general (thickness 1.6) (legacy_teardrops no))', '  (paper "A4")', '  (layers']
for num, nm, typ, alias in [(0, "F.Cu", "signal", None), (31, "B.Cu", "signal", None), (32, "B.Adhes", "user", "B.Adhesive"),
                            (33, "F.Adhes", "user", "F.Adhesive"), (34, "B.Paste", "user", None), (35, "F.Paste", "user", None),
                            (36, "B.SilkS", "user", "B.Silkscreen"), (37, "F.SilkS", "user", "F.Silkscreen"), (38, "B.Mask", "user", None),
                            (39, "F.Mask", "user", None), (40, "Dwgs.User", "user", "User.Drawings"), (41, "Cmts.User", "user", "User.Comments"),
                            (42, "Eco1.User", "user", "User.Eco1"), (43, "Eco2.User", "user", "User.Eco2"), (44, "Edge.Cuts", "user", None),
                            (45, "Margin", "user", None), (46, "B.CrtYd", "user", "B.Courtyard"), (47, "F.CrtYd", "user", "F.Courtyard"),
                            (48, "B.Fab", "user", None), (49, "F.Fab", "user", None)]:
    pcb.append(f'    ({num} {q(nm)} {typ}' + (f' {q(alias)}' if alias else '') + ')')
pcb += ['  )', '  (setup (pad_to_mask_clearance 0))', '  (net 0 "")']
for n in NETS:
    pcb.append(f'  (net {NETNUM[n]} {q(n)})')

for p in P:
    fpd = FP[p["fp"]]
    x, y = OX + p["pcb"][0], OY + p["pcb"][1]
    path = f'  (path "/{p["uuid"]}")' if p["sym"] else ""
    pcb.append(f'  (footprint "araTrain:{p["fp"]}" (layer "F.Cu") (uuid {q(U())}) (at {f(x)} {f(y)})')
    rx, ry, rj = fpd["crt"][0] + 1.5, fpd["crt"][1] - 1.2, ""
    nm = fpd["name"]
    if p["ref"] == "D1":                      # inside the body, right of the band (type printed above)
        rx, ry, rj = 5.6, 0, ""
    elif p["ref"] == "J17":                     # inside the block, under the screws
        rx, ry, rj = 11.9, 4.6, "right"
    elif nm == "R_Axial_P5.08mm_Standing":     # between the pads, reading up
        rx, ry, rj = 0, 2.54, ""
    elif nm == "R_Axial_P10.16mm_AlongY":      # inside the body, upper half, reading up (value in the lower half)
        rx, ry, rj = 0, 3.6, ""
    elif nm == "R_Axial_P7.62mm_AlongY":
        rx, ry, rj = 0, 2.6, ""
    elif p["ref"] in ("J10", "J3", "J7", "J19", "J20"):   # inside the block, top left, above the first pin label
        rx, ry, rj = -4.1, -1.6, ""
    elif p["ref"] in ("J4", "J5", "J11", "J12", "J6"):  # inside the block, under the screws
        rx, ry, rj = 2.5, 4.6, ""
    elif nm.endswith("_Up"):                      # below the block, clear of the top edge
        rx, ry = fpd["crt"][0] + 2.1, -4.0       # inside the block outline, above the screws
    elif nm.startswith("Relay_"):               # inside the relay body
        rx, ry = 8.3, 2.5
    elif nm.endswith("_Vertical"):              # under the standing part
        rx, ry = 0, 7.1
    elif nm.startswith("MeanWell_LDD"):         # inside the driver outline
        rx, ry = 3.81, 8.9
    elif nm.startswith("C_Disc"):               # v2.3: inside the outline, between the pads (value centred above)
        rx, ry, rj = 2.54, 0, ""
    elif nm == "R_Axial_P10.16mm":             # v2.3: inside the body (value centred above)
        rx, ry, rj = 5.08, 0, ""
    elif nm.endswith("_Horizontal") and nm.startswith("Pin"):   # v2.3: centred above the header's outline
        rx, ry, rj = 2.7, -2.1, ""
    elif nm.endswith(("_Right", "_Left")):      # under the block
        rx, ry = fpd["crt"][0] + 1.5, fpd["crt"][3] + 0.9
    elif nm.startswith("Fuse_TR5"):              # inside the socket outline, under the pads
        rx, ry = 0, 3.0
    elif nm.endswith("_Horizontal"):            # inside the holder outline, between the two clips
        rx, ry = 4.95, 1.7
    elif nm.startswith("Fuseholder_"):
        rx, ry = 1.7, 4.95
    elif nm.startswith("TO-92"):                # top left, beside the outline's sloping side (type centred underneath)
        rx, ry, rj = 1.2, -3.6, "right"          # v2.3 DRC: above the outline's arc (top at -2.9): clear of the outline's arc
    elif nm.startswith("Arduino_Nano"):         # inside the outline, above ARDUINO / NANO ESP32
        rx, ry, rj = 7.62, 14.6, ""
    elif nm.startswith("DIP-14"):               # inside the outline, under LEVEL SHIFTER / 74AHCT125
        rx, ry, rj = 3.81, 14.2, ""
    elif nm.startswith("JST_XH"):               # to the right of the socket
        rx, ry, rj = fpd["crt"][2] + 0.2, 0.2, "left"
    elif nm.startswith("PinHeader"):            # beside the connector (J9: right, clear of the relay)
        rx, ry, rj = (0, -2.1, "") if p["ref"] == "J9" else (fpd["crt"][0] - 0.2, 0, "right")
    elif nm.startswith("MountingHole"):
        rx, ry = 0, (4.4 if p["pcb"][1] < BOARD_H / 2 else -4.4)
    jst = f' (justify {rj})' if rj else ''
    _ra, _rs = (90, 0.8) if nm in ("R_Axial_P5.08mm_Standing", "R_Axial_P10.16mm_AlongY", "R_Axial_P7.62mm_AlongY") else ((0, 0.8) if nm in ("D_DO-35_P5.08mm_Standing", "D_DO-35_P10.16mm") else ((0, 0.8) if nm in ("R_Axial_P10.16mm", "C_Disc_P5.08mm") else (0, 0.9)))
    pcb.append(f'    (property "Reference" {q(NEWREF[p["ref"]])} (at {f(rx)} {f(ry)} {_ra}) (layer "F.SilkS") (uuid {q(U())}) (effects (font (size {_rs} {_rs}) (thickness {_rs * 0.155:.3f})){jst}))')
    pcb.append(f'    (property "Value" {q(p["val"])} (at 0 {f(fpd["crt"][3] + 1)} 0) (layer "F.Fab") (uuid {q(U())}) (effects (font (size 1 1) (thickness 0.15))))')
    # component values on the silkscreen: resistors inside the body, capacitors and transistors beside it
    vt = None
    ang = 0
    if p["fp"] == "R_Axial_P10.16mm":
        vt = (5.08, -1.85, "", 0.8)                        # v2.3: centred above the body
    elif p["fp"] == "R_Axial_P7.62mm":
        vt = (3.81, 0, "", 0.6)
    elif p["fp"] == "R_Axial_P7.62mm_AlongY":
        vt, ang = (0, 5.1, "", 0.6), 90
    elif p["fp"] == "R_Axial_P10.16mm_AlongY":
        vt, ang = (0, 6.6, "", 0.8), 90
    elif p["fp"] == "TO-92_Inline_Wide":
        vt, ang = (7.6, -0.1, "", 0.8), 90                 # right side of the transistor, reading up (between it and the divider)                      # v2.3: top right, opposite the reference, clear of the arc
    elif p["fp"] == "C_Disc_P5.08mm":
        vt = (2.54, -2.3, "", 0.8)                         # v2.3: centred above the capacitor
    # what the part is, printed inside its outline
    PARTLAB = {"MeanWell_LDD-L_Pin": [("LED DRIVER", 3.81, 11.0, 0.8, 0), ("LDD-350L", 3.81, 12.4, 0.8, 0)],
               "DIP-14_W7.62mm_Socket": [("LEVEL SHIFTER", 3.0, 7.62, 0.8, 90), ("74AHCT125", 4.6, 7.62, 0.8, 90)],
               "Arduino_Nano_ESP32_Socket": [("ARDUINO", 7.62, 16.4, 1.0, 0), ("NANO ESP32", 7.62, 18.0, 1.0, 0), ("MAIN CONTROLLER", 7.62, 19.6, 0.8, 0)],
               "Relay_DPDT_Omron_G5V-2": [("RELAY", 8.3, 4.2, 0.8, 0), ("G5V-2 12V", 8.3, 5.6, 0.8, 0)],
               "D_DO-35_P10.16mm": [("1N4148", 5.08, -1.75, 0.8, 0)],
               "D_DO-35_P5.08mm_Standing": [("1N4148", 2.54, 1.6, 0.5, 0)]}
    for (lt, lx, ly, ls, la) in PARTLAB.get(p["fp"], []):
        pcb.append(f'    (fp_text user {q(lt)} (at {f(lx)} {f(ly)} {la}) (layer "F.SilkS") (uuid {q(U())}) (effects (font (size {f(ls)} {f(ls)}) (thickness {f(ls * 0.15)}))))')
    if vt:
        vx, vy, vj, vs = vt
        pcb.append(f'    (fp_text user {q(p["val"])} (at {f(vx)} {f(vy)} {ang}) (layer "F.SilkS") (uuid {q(U())}) (effects (font (size {f(vs)} {f(vs)}) (thickness {f(vs * 0.15)}))' + (f' (justify {vj})' if vj else '') + '))')
    if path:
        pcb.append(path)
    pcb.append('    (attr through_hole)')
    pcb += fp_body(fpd, p["nets"], "    ")
    pcb.append('  )')

# board outline
# board outline with 4 mm corner radius (concentric with the mounting holes, 4 mm in from each edge)
CORNER_R = 4.0
def outline(w, h, r):
    E = '(stroke (width 0.1) (type default)) (layer "Edge.Cuts")'
    k = r * (1 - 0.5 ** 0.5)
    L = lambda x1, y1, x2, y2: pcb.append(f'  (gr_line (start {f(OX + x1)} {f(OY + y1)}) (end {f(OX + x2)} {f(OY + y2)}) {E} (uuid {q(U())}))')
    A = lambda s, m, e: pcb.append(f'  (gr_arc (start {f(OX + s[0])} {f(OY + s[1])}) (mid {f(OX + m[0])} {f(OY + m[1])}) (end {f(OX + e[0])} {f(OY + e[1])}) {E} (uuid {q(U())}))')
    L(r, 0, w - r, 0); L(w, r, w, h - r); L(w - r, h, r, h); L(0, h - r, 0, r)
    A((w - r, 0), (w - k, k), (w, r)); A((w, h - r), (w - k, h - k), (w - r, h))
    A((r, h), (k, h - k), (0, h - r)); A((0, r), (k, k), (r, 0))
outline(BOARD_W, BOARD_H, CORNER_R)

# silkscreen labels for every connector pin and a title
def silk(text, x, y, size=1.0, just="left", mirror=True, angle=0):
    if MIRROR and mirror:
        x = BOARD_W - x
        just = {"left": "right", "right": "left"}.get(just, just)
    pcb.append(f'  (gr_text {q(text)} (at {f(OX + x)} {f(OY + y)} {angle}) (layer "F.SilkS") (uuid {q(U())}) (effects (font (size {f(size)} {f(size)}) (thickness {f(size * 0.15)}))' + (f' (justify {just})' if just else '') + '))')

def silk_back(text, x, y, size=1.0):
    pcb.append(f'  (gr_text {q(text)} (at {f(OX + x)} {f(OY + y)} 0) (layer "B.SilkS") (uuid {q(U())}) (effects (font (size {f(size)} {f(size)}) (thickness {f(size * 0.15)})) (justify mirror)))')

# licence: two lines in the bottom-left space between H3, J10 WHEEL SENSOR and J11 E-STOP
silk("open source", 16.6, 94.1, 0.8, "", mirror=False)
silk("MIT / CERN-OHL-P", 16.6, 95.4, 0.8, "", mirror=False)   # front, reading up the gap right of the lamp boxes
# v2.3: board title in the open space right of J4 / J6 (SYREN 1 / SYREN 2)
# loco and title centred in the space between the SYREN labels (x 13.6), the lamp box (x 28.69),
# "SENSOR 1 A" (bottom y 20.93) and the TEMP 1 outline (y 40.2)
silk("araTrain", 21.15, 33.43, 2.2, "", mirror=False)
silk("controller v2.3", 21.15, 36.43, 1.15, "", mirror=False)

# v2.3: the app's loco (red Plymouth-style shunter) as front silkscreen line art above the title. Drawn from the app's
# 300 x 162 SVG: solid where the icon is dark (frame, wheels, buffers, roof, dome, stack), outlined for the red body.
def loco_silk(x0, y0, width):
    k = width / 292.0                            # icon units -> mm (icon spans x 4..296, y -3..148)
    X = lambda u: OX + x0 + (u - 4) * k
    Y = lambda v: OY + y0 + (v + 3) * k
    sw = 0.15
    def rect(x1, y1, x2, y2, fill):
        pcb.append(f'  (gr_rect (start {f(X(x1))} {f(Y(y1))}) (end {f(X(x2))} {f(Y(y2))}) (stroke (width {sw}) (type solid)) '
                   f'(fill {"solid" if fill else "none"}) (layer "F.SilkS") (uuid {q(U())}))')
    def circ(cx, cy, r, fill):
        pcb.append(f'  (gr_circle (center {f(X(cx))} {f(Y(cy))}) (end {f(X(cx + r))} {f(Y(cy))}) (stroke (width {sw}) (type solid)) '
                   f'(fill {"solid" if fill else "none"}) (layer "F.SilkS") (uuid {q(U())}))')
    def poly(pts, fill):
        xy = " ".join(f"(xy {f(X(u))} {f(Y(v))})" for u, v in pts)
        pcb.append(f'  (gr_poly (pts {xy}) (stroke (width {sw}) (type solid)) (fill {"solid" if fill else "none"}) (layer "F.SilkS") (uuid {q(U())}))')
    circ(96, 131, 17, False); circ(206, 131, 17, False)            # wheels: outline only, so the part below the frame is a ring
    rect(26, 96, 274, 136, True)                                    # frame (hides the top of each wheel)
    rect(8, 103, 26, 115, True); rect(274, 103, 292, 115, True)     # buffer beams
    rect(28, 4, 132, 96, False)                                     # cab
    rect(23, -3, 137, 6, True)                                      # cab roof
    rect(40, 17, 66, 57, False)                                     # door window
    rect(78, 14, 126, 60, False)                                    # front windows,
    pcb.append(f'  (gr_line (start {f(X(102))} {f(Y(14))}) (end {f(X(102))} {f(Y(60))}) (stroke (width {sw}) (type solid)) '
               f'(layer "F.SilkS") (uuid {q(U())}))')                # split by a bar (a line: KiCad drops 2-point polygons)
    poly([(132, 42), (258, 42), (268, 52), (268, 96), (132, 96)], False)  # hood, rounded nose
    import math as _m                                               # sand dome
    poly([(178, 42)] + [(190 - 12 * _m.cos(a / 8 * _m.pi), 36 - 12 * _m.sin(a / 8 * _m.pi)) for a in range(9)] + [(202, 42)], True)
    rect(228, 12, 239, 42, True); rect(226, 11, 241, 15, True)      # exhaust stack and cap
    circ(263, 60, 5, False)                                         # headlamp
loco_silk(21.15 - 6.25, 24.13, 12.5)
PINLAB = {"J6": ["IN", "GND"], "J7": ["+12V", "GND", "OUT"], "J3": ["S1", "0V", "5V"],
          "J2": ["+24V", "GND"], "J4": ["+", "-"], "J5": ["+", "-"],
          "J10": ["S1", "0V"], "J11": ["+", "-"], "J12": ["A2+", "A2-"], "J15": ["+12V", "GND"], "J17": ["COM", "NC", "NO"], "J19": ["3V3", "GND", "DQ"], "J20": ["3V3", "GND", "DQ"], "J18": ["+24V", "GND"]}
J16LAB = ["GND", "GND", "12V", "12V", "SDA", "GND", "SCL", "GND"]
for p in P:
    if p["ref"] not in PINLAB:
        continue
    fpd = FP[p["fp"]]; bx, by = p["pcb"]
    for (num, px, py, *_), txt in zip(fpd["pads"], PINLAB[p["ref"]]):
        if fpd["name"].endswith("Down"):
            silk(txt, bx + px, by + py - 2.4, 0.8, "", mirror=False)
        elif fpd["name"].endswith("Up"):
            silk(txt, bx + px, by + py + 2.5, 0.8, "", mirror=False)
        elif fpd["name"].endswith("_Left"):          # v2.3: inside the block, left of each screw (name outside)
            silk(txt, bx + px - 1.9, by + py, 0.8, "right", mirror=False)
        else:
            silk(txt, bx + px - 4.4, by + py, 0.9, "right", mirror=False)
for p in P:
    if p["ref"] == "J16":
        bx, by = p["pcb"]
        for i, txt in enumerate(J16LAB):
            silk(txt, bx - 1.5, by + i * 2.54, 0.8, "right", mirror=False)
        silk("SOUND", bx, by + 7 * 2.54 + 2.6, 0.8, "", mirror=False)   # v2.3: centred under the header
silk("INA228", BOARD_W - 1.35, 49.41, 0.8, "", mirror=False, angle=90)   # v2.3: between the header outline and the board edge
for i, t in enumerate(["GND", "3V3", "SDA", "SCL"]):
    silk(t, BOARD_W - 5.54, 45.6 + 2.54 * i, 0.8, "right", mirror=False)
_j17 = next(p for p in P if p["ref"] == "J17")["pcb"]
silk("2 A max", _j17[0] + 5.0, 96.6, 0.8, "", mirror=False)

# function labels outside the parts (v2.1)
def box(ref):
    p = next(p for p in P if p["ref"] == ref); c = FP[p["fp"]]["crt"]; x, y = p["pcb"]
    return x + c[0], y + c[1], x + c[2], y + c[3]
for ref, txt in (("J4", "LED 1"), ("J5", "LED 2"), ("J11", "LED 3"), ("J6", "E-STOP")):
    x1, y1, x2, y2 = box(ref)                 # above the block, outside it
    silk(txt, (x1 + x2) / 2, y1 - 0.7, 0.8, "", mirror=False)
for ref, txt, side, end in (("J15", "12V IN", "right", "top"), ("J18", "24V OUT", "left", "top"), ("J2", "24V IN", "left", "bottom")):
    x1, y1, x2, y2 = box(ref)                 # v2.3: outside the block, beside its top or bottom corner
    ty = y1 + 0.8 if end == "top" else y2 - 1.3      # top: text top level with the block outline's top
    if side == "left":
        silk(txt, x1 - 0.2, ty, 0.8, "right", mirror=False)
    else:
        silk(txt, x2 + 0.2, ty, 0.8, "left", mirror=False)
for ref, txt in (("F1", "LED 1 500mA"), ("F2", "LED 2 500mA"), ("F3", "LED 3 500mA")):
    x1, y1, x2, y2 = box(ref)                 # under the socket
    silk(txt, (x1 + x2) / 2, y2 + 0.9, 0.8, "", mirror=False)
x1, y1, x2, y2 = box("F7")                    # beside the holder, towards the board edge
silk("MAIN 1 A", (x1 + x2) / 2, y2 + 0.3, 0.8, "", mirror=False)
x1, y1, x2, y2 = box("F5")
silk("SOUND 5 A", (x1 + x2) / 2, y2 + 0.3, 0.8, "", mirror=False)
for ref, txt in (("F6", "SENSOR 1 A"),):
    x1, y1, x2, y2 = box(ref)                 # under the holder, tucked up against it (v2.3)
    silk(txt, (x1 + x2) / 2, y2 + 0.3, 0.8, "", mirror=False)
for ref, txt in (("J10", "SYREN 2"), ("J3", "SYREN 1"), ("J19", "TEMP 1"), ("J20", "TEMP 2"), ("J7", "WHEEL SENSOR")):
    p_ = next(p for p in P if p["ref"] == ref); bx, by = p_["pcb"]
    n_ = len(FP[p_["fp"]]["pads"])            # v2.3: outside the block, just right of it, reading up
    silk(txt, bx + 5.2, by + (n_ - 1) * 2.5, 0.8, "", mirror=False, angle=90)
x1, y1, x2, y2 = box("F8")                    # under the holder, like F7 and F5 above it
silk("24V OUT 5 A", (x1 + x2) / 2, y2 + 0.9, 0.8, "", mirror=False)

silk("USB", 17.5, 2.0, 0.9)
# outlines round the circuit groups: the four lamp channels (fuse, driver, transistor, resistors) and the relay
def silk_path(pts, closed=True):
    pts = list(pts) + ([pts[0]] if closed else [])
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        pcb.append(f'  (gr_line (start {f(OX + x1)} {f(OY + y1)}) (end {f(OX + x2)} {f(OY + y2)}) (stroke (width 0.15) (type default)) (layer "F.SilkS") (uuid {q(U())}))')
LT, LB, LL, LR = 21.9, 75.4, 28.69, 67.6      # v2.3: three cells (AUX 2's cell removed)
silk_path([(LL, LT), (LR, LT), (LR, LB), (LL, LB)])
# v2.3: outlines round each probe's resistors (level with its terminal block) and round the wheel-sensor parts
silk_path([(14.6, 40.2), (27.9, 40.2), (27.9, 56.2), (14.6, 56.2)])        # TEMP 1: R13, R14
silk_path([(14.6, 56.8), (27.9, 56.8), (27.9, 73.0), (14.6, 73.0)])        # TEMP 2: R15, R16
silk_path([(14.6, 75.4), (27.9, 75.4), (27.9, 86.4), (14.6, 86.4)])        # WHEEL SENSOR: R20, C3
for xd in (41.69, 54.69):                # one cell per lamp channel
    silk_path([(xd, LT), (xd, LB)], closed=False)
silk_path([(28.69, 76.2), (69.9, 76.2), (69.9, 70.6), (84.5, 70.6), (84.5, 76.2), (97.9, 76.2), (97.9, 87.9), (75.6, 87.9), (75.6, 85.3), (28.69, 85.3)])
silk("LED loops float: never join to GND", 68.9, 62.6, 0.8, "", mirror=False, angle=90)

# ground pour on the back, kept back from the edge
for layer in ("B.Cu", "F.Cu"):      # GND on both sides, so traces on one side don't cut ground into islands
    pcb.append(f'  (zone (net {NETNUM["GND"]}) (net_name "GND") (layer "{layer}") (uuid {q(U())}) (hatch edge 0.5) (connect_pads (clearance 0.5)) (min_thickness 0.25) (filled_areas_thickness no) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5) (island_removal_mode 0))')
    pcb.append(f'    (polygon (pts (xy {f(OX + 0.5)} {f(OY + 0.5)}) (xy {f(OX + BOARD_W - 0.5)} {f(OY + 0.5)}) (xy {f(OX + BOARD_W - 0.5)} {f(OY + BOARD_H - 0.5)}) (xy {f(OX + 0.5)} {f(OY + BOARD_H - 0.5)})))')
    pcb.append('  )')
pcb.append(')')
open(f"{OUT}/{PROJ}.kicad_pcb", "w").write("\n".join(pcb) + "\n")

# ---------------------------------------------------------------- symbol s-expr
def sym_def(s, prefix=""):
    nm = s["name"]
    o = [f'  (symbol {q(prefix + nm)} (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         f'    (property "Reference" {q(s["ref"])} (at 0 {f(s["box"][3] + 1.27)} 0) (effects (font (size 1.27 1.27))))',
         f'    (property "Value" {q(nm)} (at 0 {f(s["box"][1] - 1.27)} 0) (effects (font (size 1.27 1.27))))',
         f'    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
         f'    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
         f'    (symbol {q(nm + "_0_1")}',
         f'      (rectangle (start {f(s["box"][0])} {f(s["box"][1])}) (end {f(s["box"][2])} {f(s["box"][3])}) (stroke (width 0.254) (type default)) (fill (type background)))',
         '    )',
         f'    (symbol {q(nm + "_1_1")}']
    for (num, pname, x, y, ang) in s["pins"]:
        length = 2.54 if abs(x) > 3 or abs(y) > 3 else 1.27
        if nm in ("R", "C"):
            length = 1.27
        if nm == "Q_NPN_EBC":
            length = 2.54
        o.append(f'      (pin passive line (at {f(x)} {f(y)} {ang}) (length {f(length)}) (name {q(pname)} (effects (font (size 1.016 1.016)))) (number {q(num)} (effects (font (size 1.016 1.016)))))')
    o += ['    )', '  )']
    return o

lib = ['(kicad_symbol_lib', '  (version 20231120)', '  (generator "aratrain_gen")', '  (generator_version "1.0")']
for s in SYM.values():
    lib += sym_def(s)
lib.append(')')
open(f"{OUT}/araTrain.kicad_sym", "w").write("\n".join(lib) + "\n")

# ---------------------------------------------------------------- schematic
ROOT = U()
sch = ['(kicad_sch', '  (version 20231120)', '  (generator "eeschema")', '  (generator_version "8.0")', f'  (uuid {q(ROOT)})', '  (paper "A3")',
       '  (title_block (title "araTrain controller carrier board") (rev "1.0") (comment 1 "Nets are joined by matching labels"))', '  (lib_symbols']
for s in SYM.values():
    sch += ["  " + l for l in sym_def(s, "araTrain:")]
sch.append('  )')

sch_nets = {}      # net -> list of (ref, pin) seen through labels, for cross-checking
for p in P:
    if not p["sym"]:
        continue
    s = SYM[p["sym"]]
    X, Y = p["sch"]
    sch.append(f'  (symbol (lib_id {q("araTrain:" + s["name"])}) (at {f(X)} {f(Y)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {q(p["uuid"])})')
    sch.append(f'    (property "Reference" {q(NEWREF[p["ref"]])} (at {f(X)} {f(Y - s["box"][3] - 2.54)} 0) (effects (font (size 1.27 1.27))))')
    sch.append(f'    (property "Value" {q(p["val"])} (at {f(X)} {f(Y - s["box"][1] + 2.54)} 0) (effects (font (size 1.27 1.27))))')
    sch.append(f'    (property "Footprint" {q("araTrain:" + p["fp"])} (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    sch.append(f'    (property "Datasheet" "" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    sch.append(f'    (property "Description" {q(remap_text(p["descr"]))} (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    for (num, _, _, _, _) in s["pins"]:
        sch.append(f'    (pin {q(num)} (uuid {q(U())}))')
    sch.append(f'    (instances (project {q(PROJ)} (path {q("/" + ROOT)} (reference {q(NEWREF[p["ref"]])}) (unit 1))))')
    sch.append('  )')
    for (num, pname, x, y, ang) in s["pins"]:
        px, py = X + x, Y - y                   # library Y is up, schematic Y is down
        net = p["nets"].get(num)
        if net is None:
            sch.append(f'  (no_connect (at {f(px)} {f(py)}) (uuid {q(U())}))')
            continue
        sch_nets.setdefault(net, []).append((p["ref"], num))
        rot, just = {0: (180, "right"), 180: (0, "left"), 270: (90, "left"), 90: (270, "left")}[ang]
        sch.append(f'  (label {q(net)} (at {f(px)} {f(py)} {rot}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(U())}))')

notes = ["araTrain controller carrier board - through-hole, plug-in modules.",
         "Every connection is made by matching net labels on the pins.",
         "LED loops (LED_F+/- , LED_R+/-) must float: never connect them to GND.",
         "Q1/Q2: 2N3904 (E-B-C). A 2N7000 (S-G-D) also fits: change R5/R6 to 100 R.",
         "J9 goes to an INA228 breakout by a short 4-wire cable; shunt sense wires go to the breakout.",
         "K1: G5V-2 DC12 relay on D7 (Q5 driver). Poles paralleled: one SPDT output on J17, 2 A at 30 V DC max.",
         "J10 (optional second SyRen, address 129) shares the packet stream via gate 2. U4/U5 aux channels are optional."]
for i, t in enumerate(notes):
    sch.append(f'  (text {q(t)} (exclude_from_sim no) (at 20.32 {f(20.32 + i * 5.08)} 0) (effects (font (size 2 2)) (justify left bottom)) (uuid {q(U())}))')
sch.append('  (sheet_instances (path "/" (page "1")))')
sch.append(')')
open(f"{OUT}/{PROJ}.kicad_sch", "w").write("\n".join(sch) + "\n")

# ---------------------------------------------------------------- project + library tables
pro = {"board": {"design_settings": {"defaults": {}, "rules": {"min_resolved_spokes": 1}}},
       "meta": {"filename": f"{PROJ}.kicad_pro", "version": 1},
       "net_settings": {"classes": [{"name": "Default", "clearance": 0.25, "track_width": 0.3, "via_diameter": 0.8, "via_drill": 0.4,
                                     "wire_width": 6, "bus_width": 12, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                                     "diff_pair_gap": 0.25, "diff_pair_width": 0.2, "diff_pair_via_gap": 0.25, "pcb_color": "rgba(0, 0, 0, 0.000)",
                                     "schematic_color": "rgba(0, 0, 0, 0.000)"}] + [
                        dict(name=nm, clearance=cl, track_width=tw, via_diameter=0.8, via_drill=0.4, wire_width=6, bus_width=12, line_style=0,
                             microvia_diameter=0.3, microvia_drill=0.1, diff_pair_gap=0.25, diff_pair_width=0.2, diff_pair_via_gap=0.25,
                             pcb_color="rgba(0, 0, 0, 0.000)", schematic_color="rgba(0, 0, 0, 0.000)", priority=pr)
                        # priority 0 wins: the specific supply classes must beat Power's catch-all "+24V*" pattern
                        for nm, cl, tw, pr in (("Power", 0.5, 1.0, 2), ("Supply12V", 0.5, 3.5, 1), ("Supply24V", 0.5, 3.0, 0))],
                        "netclass_assignments": None,
                        "netclass_patterns": [{"netclass": "Supply24V", "pattern": pat} for pat in ("+24V_IN", "+24V_OUT")]
                                             + [{"netclass": "Power", "pattern": pat} for pat in ("+24V*", "LED_*", "RLY*", "GND", "+12V")]
                                             + [{"netclass": "Supply12V", "pattern": pat} for pat in ("+12V_IN", "+12V_OUT")],
                        "meta": {"version": 3}},
       "sheets": [[ROOT, "Root"]]}
open(f"{OUT}/{PROJ}.kicad_pro", "w").write(json.dumps(pro, indent=2) + "\n")
open(f"{OUT}/sym-lib-table", "w").write('(sym_lib_table\n  (version 7)\n  (lib (name "araTrain")(type "KiCad")(uri "${KIPRJMOD}/araTrain.kicad_sym")(options "")(descr "araTrain parts"))\n)\n')
open(f"{OUT}/fp-lib-table", "w").write('(fp_lib_table\n  (version 7)\n  (lib (name "araTrain")(type "KiCad")(uri "${KIPRJMOD}/araTrain.pretty")(options "")(descr "araTrain footprints"))\n)\n')

# ---------------------------------------------------------------- BOM
bom = {}
for p in P:
    key = (p["val"], p["fp"])
    bom.setdefault(key, []).append(NEWREF[p["ref"]])
with open(f"{OUT}/BOM.csv", "w") as fh:
    fh.write("Qty,References,Value,Footprint,Notes\n")
    notes_for = {"Arduino_Nano_ESP32_Socket": "Arduino Nano ESP32 with headers (ABX00083), plus 2 x 15-way 2.54 mm female headers on the board for it to plug into",
                 "DIP-14_W7.62mm_Socket": "SN74AHCT125N, plus a 14-pin DIP socket",
                 "MeanWell_LDD-L_Pin": "Mean Well LDD-350L (pin style); LDD-300L for 300 mA LEDs",
                 "TO-92_Inline_Wide": "2N3904 NPN (or 2N7000 with 100 R base/gate resistors)",
                 "R_Axial_P10.16mm": "1/4 W metal film", "C_Disc_P5.08mm": "Ceramic, 50 V",
                 "PinHeader_1x04_P2.54mm": "Male header", "PinHeader_1x08_P2.54mm_Horizontal": "Molex C-Grid III right-angle header, single row, 8 circuits (90121-0128 tin / 90121-0768 gold)",  "JST_XH_B4B-XH-A_1x04_P2.50mm": "JST B4B-XH-A (optional, fit instead of or as well as the pin header)", "Fuse_TR5_Socket_P5.08mm": "TR5 fuse, 500 mA time-lag (e.g. Littelfuse 372 series), in a Littelfuse 560-series socket (5.08 mm pitch)", "Fuseholder_Mini_Blade_Keystone_3568": "Mini blade (ATM) fuse, rating as in Value, in a Keystone 3568 holder", "Fuseholder_Mini_Blade_Keystone_3568_Horizontal": "Mini blade (ATM) fuse, rating as in Value, in a Keystone 3568 holder (same part, placed lying along the board)", "MountingHole_3.2mm_M3": "M3 standoffs",
                 "Relay_DPDT_Omron_G5V-2": "Omron G5V-2 DC12 (12 V coil). Both poles wired in parallel: one SPDT output, 2 A at 30 V DC",
                 "D_DO-35_P10.16mm": "1N4148 (or 1N4001), band (cathode) on the square pad", "R_Axial_P7.62mm_AlongY": "1/4 W metal film, 7.62 mm lead spacing",
                 "R_Axial_P5.08mm_Standing": "1/4 W metal film, mounted standing on end (5.08 mm pad spacing)",
                 "R_Axial_P10.16mm_AlongY": "1/4 W metal film, 10.16 mm lead spacing",
                 "D_DO-35_P5.08mm_Standing": "1N4148, mounted standing: body over the square pad (cathode), band down"}
    _nat = lambda r: (_re.match(r"[A-Z]+", r).group(0), int(_re.search(r"\d+", r).group(0)))
    for (val, fp), refs in sorted(((k, sorted(v, key=_nat)) for k, v in bom.items()), key=lambda kv: _nat(kv[1][0])):
        nt = notes_for.get(fp, "5.0 mm pitch screw terminal" if fp.startswith("Terminal") else "")
        fh.write(f'{len(refs)},"{" ".join(refs)}",{val},{fp},"{nt}"\n')

json.dump(REFMAP, open("/home/claude/pcb/refmap.json", "w"))
json.dump(NEWREF, open("/home/claude/pcb/newref_full.json", "w"))
json.dump(dict(parts=P, nets=NETS, sch_nets=sch_nets, board=(BOARD_W, BOARD_H)), open("/home/claude/pcb/design.json", "w"), indent=1, default=str)
print("parts", len(P), "nets", len(NETS))
