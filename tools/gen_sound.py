"""
Generate the araTrain controller carrier board as a KiCad 8 project:
schematic (net labels), symbol + footprint libraries, placed PCB with nets,
BOM and a preview SVG. Through-hole parts, plug-in modules.
"""
import os, uuid, json, math

OUT = "/home/claude/pcb/araTrain_Sound"
PROJ = "araTrain_Sound"
os.makedirs(OUT + "/araTrain.pretty", exist_ok=True)

def U():
    return str(uuid.uuid4())

# ---------------------------------------------------------------- footprints
# Each footprint: pads [(num, x, y, shape, (w,h), drill)], silk [(x1,y1,x2,y2)], courtyard (x1,y1,x2,y2), fab text
def fp_r_axial():
    return dict(name="R_Axial_P10.16mm", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 10.16, 0, "circle", (1.6, 1.6), 0.8)],
                silk=[(2.2, -1.0, 7.96, -1.0), (2.2, 1.0, 7.96, 1.0), (2.2, -1.0, 2.2, 1.0), (7.96, -1.0, 7.96, 1.0)],
                crt=(-1.1, -1.4, 11.26, 1.4))

def fp_c_disc():
    return dict(name="C_Disc_P5.08mm", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 5.08, 0, "circle", (1.6, 1.6), 0.8)],
                silk=[(-0.6, -1.6, 5.68, -1.6), (-0.6, 1.6, 5.68, 1.6)], crt=(-1.1, -1.9, 6.18, 1.9))

def fp_solder_jumper():
    # open solder jumper: two pads 0.3 mm apart on the top copper; bridge them with a blob of solder to close it
    return dict(name="SolderJumper_2_P1.3mm_Open", pads=[("1", 0, 0, "smd", (1.0, 1.5), 0), ("2", 1.3, 0, "smd", (1.0, 1.5), 0)],
                silk=[(-0.9, -1.1, 2.2, -1.1), (-0.9, 1.1, 2.2, 1.1), (-0.9, -1.1, -0.9, 1.1), (2.2, -1.1, 2.2, 1.1)],
                crt=(-1.2, -1.35, 2.5, 1.35))

def fp_c_disc_y():
    # the same disc capacitor standing the other way: pads one above the other (for tight spots)
    return dict(name="C_Disc_P5.08mm_AlongY", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 0, 5.08, "circle", (1.6, 1.6), 0.8)],
                silk=[(-1.6, -0.6, -1.6, 5.68), (1.6, -0.6, 1.6, 5.68)], crt=(-1.9, -1.1, 1.9, 6.18))

def fp_to92():
    # pad 1 = emitter/source, 2 = base/gate, 3 = collector/drain (2N3904 EBC or 2N7000 SGD, flat face to the front)
    return dict(name="TO-92_Inline_Wide", pads=[("1", 0, 0, "rect", (1.5, 1.5), 0.8), ("2", 2.54, 0, "circle", (1.5, 1.5), 0.8),
                ("3", 5.08, 0, "circle", (1.5, 1.5), 0.8)],
                silk=[(-1.2, 1.6, 6.28, 1.6)], arc=True, crt=(-1.7, -3.4, 6.78, 2.1))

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

def fp_header4_y():
    # the same 4-pin header standing the other way: pins in a column
    pads = [(str(i + 1), 0, i * 2.54, "rect" if i == 0 else "circle", (1.7, 1.7), 1.0) for i in range(4)]
    return dict(name="PinHeader_1x04_P2.54mm_AlongY", pads=pads,
                silk=[(-1.33, -1.33, 1.33, -1.33), (-1.33, 8.95, 1.33, 8.95), (-1.33, -1.33, -1.33, 8.95), (1.33, -1.33, 1.33, 8.95)],
                crt=(-1.8, -1.8, 1.8, 9.42))

def fp_cp_radial_plus_right():
    # the 470 uF can mirrored: + lead (square pad 1) on the right
    return dict(name="CP_Radial_D10.0mm_P5.00mm_PlusRight", pads=[("1", 5.0, 0, "rect", (2.0, 2.0), 1.0), ("2", 0, 0, "circle", (2.0, 2.0), 1.0)],
                silk=[(7.2, -1.6, 7.2, 1.6)], circle=None, ring=(2.5, 5.1), crt=(-3.0, -5.6, 8.0, 5.6))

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
                crt=(x1 - 0.5, y1 - 0.5, x2 + 0.5, y2 + 0.5))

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
                silk=[(-9.46, -1.33, -1.26, -1.33), (-9.46, L + 1.33, -1.26, L + 1.33), (-9.46, -1.33, -9.46, L + 1.33), (-1.26, -1.33, -1.26, L + 1.33)],   # outline kept 0.3 mm inside the board edge
                crt=(-10.26, -1.8, 1.2, L + 1.8))

def fp_module_header_col(name, n, w, l):
    # the same module turned 90 degrees: header in a column (pads along y), module body extending to the right
    pads = [(str(i + 1), 0, i * 2.54, "rect" if i == 0 else "circle", (1.7, 1.7), 1.0) for i in range(n)]
    cy = (n - 1) * 2.54 / 2
    x1, x2, y1, y2 = -2.5, -2.5 + l, cy - w / 2, cy + w / 2
    return dict(name=name, pads=pads, silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)],
                crt=(x1 - 0.5, y1 - 0.5, x2 + 0.5, y2 + 0.5))

def fp_amp_module():
    # Adafruit 1752 MAX9744 amplifier board: outline 53.34 x 40.64 mm (from Adafruit's .brd), held on four standoffs.
    # It plugs in, component side up, on its 14-pin 0.1" header (JP2) into a socket here. Positions from Adafruit's
    # board file, Eagle y flipped (KiCad y = 40.64 - Eagle y): JP2 at (26.67, 2.54) -> header along the bottom edge,
    # pin 1 (RIN) on the left; 2.5 mm mounting holes at (2.54 | 50.8, 2.54 | 38.1).
    W_, H_ = 53.34, 40.64
    holes = [("", x, y, "npth", (2.7, 2.7), 2.7) for x, y in ((2.54, 2.54), (W_ - 2.54, 2.54), (2.54, H_ - 2.54), (W_ - 2.54, H_ - 2.54))]
    HDR_X0, HDR_Y = 26.67 - 6.5 * 2.54, H_ - 2.54
    holes += [(str(i + 1), HDR_X0 + i * 2.54, HDR_Y, "rect" if i == 0 else "circle", (1.7, 1.7), 1.0) for i in range(14)]
    return dict(name="Module_Adafruit_MAX9744_Header", pads=holes,
                silk=[(0, 0, W_, 0), (0, H_, W_, H_), (0, 0, 0, H_), (W_, 0, W_, H_)], crt=(-0.5, -0.5, W_ + 0.5, H_ + 0.5))

def fp_wirepads4():
    # four solder pads for the speaker wires from the amplifier, 3.5 mm apart (pads along y)
    pads = [(str(i + 1), 0, i * 3.5, "rect" if i == 0 else "circle", (2.0, 2.0), 1.0) for i in range(4)]
    return dict(name="WirePads_1x04_P3.50mm", pads=pads, silk=[], crt=(-1.5, -1.5, 1.5, 3 * 3.5 + 1.5))

def fp_wirepads2():
    # two large solder pads for wires, 5.08 mm apart (pads along y)
    return dict(name="WirePads_1x02_P5.08mm", pads=[("1", 0, 0, "rect", (2.2, 2.2), 1.2), ("2", 0, 5.08, "circle", (2.2, 2.2), 1.2)],
                silk=[], crt=(-1.6, -1.6, 1.6, 6.68))

def fp_microsd254():
    # Adafruit 254 microSD breakout, from Adafruit's board file (31.75 x 25.4 mm, four 2.2 mm holes, 8-pin header).
    # Drawn turned 180 degrees from the Eagle file (x' = 31.75 - x, y' = y): header on the left, pin 1 (5V) at the top,
    # card slot at the right-hand end. Origin = pin 1 (Eagle 30.48, 3.683).
    ox, oy = 1.27, 3.683
    pads = [(str(i + 1), 0, i * 2.54, "rect" if i == 0 else "circle", (1.7, 1.7), 1.0) for i in range(8)]
    pads += [("", (31.75 - xe) - ox, ye - oy, "npth", (2.2, 2.2), 2.2) for xe, ye in ((2.54, 2.54), (2.54, 22.86), (22.86, 2.54), (22.86, 22.86))]
    x1, y1, x2, y2 = -ox, -oy, 31.75 - ox, 25.4 - oy
    return dict(name="Module_Adafruit_microSD_254", pads=pads, silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)],
                crt=(x1 - 0.25, y1 - 0.25, x2 + 0.25, y2 + 0.25))

def fp_module_header_col180(name, n, w, l):
    # the column version turned 180 degrees: header on the RIGHT end (pin 1 at the bottom), module body to the left
    f = fp_module_header_col(name, n, w, l)
    f["pads"] = [(nm, -x, -y, sh, sz, d) for (nm, x, y, sh, sz, d) in f["pads"]]
    f["silk"] = [(-x1, -y1, -x2, -y2) for (x1, y1, x2, y2) in f["silk"]]
    c = f["crt"]; f["crt"] = (-c[2], -c[3], -c[0], -c[1])
    return f

def fp_module_header(name, n, w, l, pad1_x):
    # plug-in module on a straight 1 x n female header; outline = the module board (approximate), pads along x
    pads = [(str(i + 1), i * 2.54, 0, "rect" if i == 0 else "circle", (1.7, 1.7), 1.0) for i in range(n)]
    cx = (n - 1) * 2.54 / 2
    x1, x2, y1, y2 = cx - w / 2, cx + w / 2, -2.5, -2.5 + l
    return dict(name=name, pads=pads, silk=[(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)],
                crt=(x1 - 0.5, y1 - 0.5, x2 + 0.5, y2 + 0.5))

def fp_cp_radial():
    return dict(name="CP_Radial_D10.0mm_P5.00mm", pads=[("1", 0, 0, "rect", (2.0, 2.0), 1.0), ("2", 5.0, 0, "circle", (2.0, 2.0), 1.0)],
                silk=[(-2.2, -1.6, -2.2, 1.6)], circle=None, ring=(2.5, 5.1), crt=(-3.0, -5.6, 8.0, 5.6))

def fp_l_radial():
    # Wurth WE-TI 7447462010 radial inductor (size 5075): 2.5 mm lead spacing, 1.0 mm holes (Wurth layout).
    # Outline drawn 7 mm across to leave room; the body is smaller.
    return dict(name="L_Radial_WE-TI_5075_P2.50mm", pads=[("1", 0, 0, "rect", (1.8, 1.8), 1.0), ("2", 2.5, 0, "circle", (1.8, 1.8), 1.0)],
                silk=[], circle=None, ring=(1.25, 3.5), crt=(-2.5, -4.0, 5.0, 4.0))

def fp_r_flat_y():
    # 1/4 W resistor lying flat, running along the board's Y axis, 10.16 mm pitch
    silk = [(-1.25, 1.93, 1.25, 1.93), (1.25, 1.93, 1.25, 8.23), (1.25, 8.23, -1.25, 8.23), (-1.25, 8.23, -1.25, 1.93)]
    return dict(name="R_Axial_P10.16mm_AlongY", pads=[("1", 0, 0, "rect", (1.6, 1.6), 0.8), ("2", 0, 10.16, "circle", (1.6, 1.6), 0.8)],
                silk=silk, circle=None, crt=(-1.4, -1.1, 1.4, 11.26))

def fp_hole():
    return dict(name="MountingHole_3.2mm_M3", pads=[("", 0, 0, "npth", (3.2, 3.2), 3.2)], silk=[], circle=3.0, crt=(-3.5, -3.5, 3.5, 3.5))

FP = {f["name"]: f for f in [fp_r_axial(), fp_c_disc(), fp_to92(), fp_dip14(), fp_nano(), fp_ldd(),
                              fp_tb(2, "down"), fp_tb(3, "down"), fp_tb(3, "up"), fp_tb(2, "up"), fp_tb(2, "right"), fp_tb(2, "left"), fp_ra_male(8), fp_ra_female(8),
                              fp_header4(), fp_hole(), fp_fuse_tr5(), fp_fuse_atm(), fp_fuse_atm_h(), fp_jst_xh4(),
                              fp_module_header_col180("Module_PCM5102A_Purple", 6, 22.0, 33.0), fp_amp_module(), fp_wirepads4(), fp_tb(4, "down"), fp_microsd254(), fp_cp_radial(), fp_l_radial(), fp_r_flat_y(), fp_c_disc_y(), fp_cp_radial_plus_right()]}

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

SYM = {s["name"]: s for s in [sym_2pin("L", "L"), sym_2pin("R", "R"), sym_2pin("C", "C"), sym_2pin("Fuse", "F"), sym_conn(2), sym_conn(3), sym_conn(4), sym_conn(6), sym_conn(8), sym_conn(14),
                               sym_nano(), sym_ahct125(), sym_ldd(), sym_npn()]}

# ---------------------------------------------------------------- the design
# parts: ref, symbol, value, footprint, pcb (x,y) board-local mm, schematic (x,y), {pin: net}
P = []
def part(ref, sym, val, fp, pcb, sch, nets, descr=""):
    P.append(dict(ref=ref, sym=sym, val=val, fp=fp, pcb=pcb, sch=sch, nets=nets, uuid=U(), descr=descr))


# ================= araTrain sound board =================
BOARD_W, BOARD_H = 100.0, 100.0
MIRROR = False
snano = {"1": "SD_SCK", "2": "+3V3_S", "4": "SDA2", "5": "SCL2", "26": "AMP_SHDN", "8": "SDA", "9": "SCL", "14": "GND", "15": "+12V",
         "16": "SD_MISO", "17": "SD_MOSI", "18": "SD_CS", "21": "I2S_DIN", "22": "I2S_LCK", "23": "I2S_BCK", "25": "LAMP_A2_PWM", "27": "GND"}
part("A1", "Arduino_Nano_ESP32", "Arduino Nano ESP32", "Arduino_Nano_ESP32_Socket", (27.4, 9), (60.96, 76.2), snano,
     "Sound Nano; plugs into 2 x 15-way female headers")
part("J1", "Conn_01x08", "FROM MAIN BOARD", "PinSocket_1x08_P2.54mm_Horizontal", (9.76, 20), (30.48, 203.2),
     {"1": "GND", "2": "GND", "3": "+12V_RAW", "4": "+12V_RAW", "5": "SDA", "6": "GND", "7": "SCL", "8": "GND"},
     "Right-angle socket; takes the main board's J5")
part("L1", "L", "1uH 8.5A", "L_Radial_WE-TI_5075_P2.50mm", (18.75, 21.6), (40.64, 147.32), {"1": "+12V_RAW", "2": "+12V"},
     "12 V input filter: Wurth WE-TI 7447462010, 1 uH, 8.5 A, DCR 15 mOhm max. With C1 it blocks switching noise")
part("C3", "C", "100nF", "C_Disc_P5.08mm", (17.46, 13.0), (55.88, 147.32), {"1": "+12V_RAW", "2": "GND"}, "12 V input filter, connector side of L1")
part("M1", "Conn_01x06", "PCM5102A module", "Module_PCM5102A_Purple", (79.9, 46.75), (152.4, 76.2),
     {"1": "GND", "2": "I2S_BCK", "3": "I2S_DIN", "4": "I2S_LCK", "5": "AGND", "6": "+3V3_S"},
     "Purple PCM5102A DAC module on a 6-way female header: SCK BCK DIN LCK GND VIN (SCK tied to GND)")
part("M2", "Conn_01x08", "microSD breakout", "Module_Adafruit_microSD_254", (61.2, 6.31), (203.2, 76.2),
     {"1": "+3V3_S", "3": "GND", "4": "SD_SCK", "5": "SD_MISO", "6": "SD_MOSI", "7": "SD_CS"},
     "Adafruit 254 microSD breakout on an 8-way female header: 5V 3V GND CLK DO DI CS CD (its regulator takes 3.3-6 V on the 5V pin)")
part("C1", "C", "470uF 25V", "CP_Radial_D10.0mm_P5.00mm_PlusRight", (16.99, 38.4), (254, 147.32), {"1": "+12V", "2": "GND"}, "Bulk capacitor for the amplifier supply")
part("C2", "C", "100nF", "C_Disc_P5.08mm", (16.95, 47.4), (279.4, 147.32), {"1": "GND", "2": "+12V"}, "12 V decoupling")
part("M3", "Conn_01x14", "Adafruit MAX9744 amplifier", "Module_Adafruit_MAX9744_Header", (37.5, 54.6), (91.44, 228.6),
     {"3": "AGND", "4": "SDA2", "5": "SCL2", "6": "+3V3_S", "7": "AMP_SHDN", "13": "GND", "14": "+12V"},
     "Adafruit 1752 MAX9744 20 W amplifier: plugs into a 14-way 0.1in socket (RIN LIN AGND SDA SCL Vi2c SHDN MUTE SYNCO SYNC AD1 AD2 GND VDD), "
     "held by M2.5 standoffs. Positions from Adafruit's board file. Audio from the DAC's jack to the amp's jack; speakers wire straight to its own terminals")
part("R1", "R", "4.7k", "R_Axial_P10.16mm", (2.1, 81.5), (106.68, 228.6), {"1": "+3V3_S", "2": "SDA2"}, "Pull-up for the amplifier I2C bus")
part("R2", "R", "4.7k", "R_Axial_P10.16mm", (2.1, 86.5), (121.92, 228.6), {"1": "+3V3_S", "2": "SCL2"}, "Pull-up for the amplifier I2C bus")
part("J4", "Conn_01x04", "I2C (cable use)", "PinHeader_1x04_P2.54mm", (14.0, 5.6), (121.92, 203.2), {"1": "GND", "2": "+3V3_S", "3": "SDA", "4": "SCL"},
     "Same pin order as the main board's J8; pin 2 is the sound Nano's 3V3")
part("F1", "Fuse", "T500mA TR5", "Fuse_TR5_Socket_P5.08mm", (19.49, 55.6), (297.18, 63.5), {"1": "+12V_RAW", "2": "+12V_A2"},
     "Aux 2 driver fuse, 500 mA time-lag TR5 (fed from the connector side of L1, so the driver's switching stays off the amp supply)")
part("U1", "LDD-L", "LDD-350L", "MeanWell_LDD-L_Pin", (15.68, 64.5), (330.2, 63.5),
     {"1": "+12V_A2", "3": "DIM_A2", "4": "GND", "6": "LED_A2+", "5": "LED_A2-"}, "Aux 2 lamp driver (12 V in: up to about 9 V of LEDs, e.g. two 1 W white in series)")
part("Q1", "Q_NPN_EBC", "2N3904", "TO-92_Inline_Wide", (27.6, 57.6), (215.9, 147.32), {"1": "GND", "2": "BASE_A2", "3": "DIM_A2"}, "Aux 2 DIM switch")
part("R3", "R", "4.7k", "R_Axial_P10.16mm_AlongY", (30.3, 63.0), (190.5, 147.32), {"1": "LAMP_A2_PWM", "2": "BASE_A2"}, "Aux 2 base resistor (D3)")
part("R4", "R", "100k", "R_Axial_P10.16mm_AlongY", (34.1, 63.0), (203.2, 147.32), {"1": "BASE_A2", "2": "GND"}, "Aux 2 base pull-down: lamp off while the Nano boots")
part("J2", "Conn_01x02", "LED 4", "TerminalBlock_1x02_P5.00mm_Down", (16.99, 91.8), (355.6, 63.5), {"1": "LED_A2+", "2": "LED_A2-"},
     "Aux 2 lamp: two 1 W LEDs in series. Floating loop: never join it to GND")
for i, (x, y) in enumerate([(4, 4), (96, 4), (4, 96), (96, 96)]):
    part(f"H{i + 1}", None, "M3", "MountingHole_3.2mm_M3", (x, y), None, {}, "Mounting hole")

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
    if fpd.get("ring"):
        cxr, rr = fpd["ring"]
        o.append(f'{indent}(fp_circle (center {f(cxr)} 0) (end {f(cxr + rr)} 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid {q(U())}))')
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
        if shape == "smd":
            o.append(f'{indent}(pad {q(num)} smd rect (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) (layers "F.Cu" "F.Mask"){net} (uuid {q(U())}))')
            continue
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
# Printed references are numbered by position, left to right, top to bottom, separately for each letter (the same
# rule as the main board). The design keeps its working names (p["ref"]) inside this script; NEWREF maps them.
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
json.dump(NEWREF, open("/home/claude/pcb/newref_sound.json", "w"))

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
    if nm.endswith("_Up"):                      # below the block, clear of the top edge
        rx, ry = fpd["crt"][0] + 2.1, -4.0       # inside the block outline, above the screws
    elif nm == "Module_Adafruit_microSD_254":   # turned module: middle of its outline
        rx, ry = 16.5, 5.6
    elif nm.startswith("L_Radial"):             # inside the ring, above the pads (value below them)
        rx, ry, rj = 1.25, -2.0, ""
    elif nm == "C_Disc_P5.08mm_AlongY":        # inside the outline between the pads, reading up (value above)
        rx, ry, rj = 0, 2.54, ""
    elif nm == "Module_PCM5102A_Purple":        # turned 180: body to the left of the header
        rx, ry = -16.5, -9.1
    elif nm == "Module_Adafruit_MAX9744_Header":
        rx, ry = 27.0, 14.0
    elif nm == "WirePads_1x04_P3.50mm":         # above the first pad
        rx, ry = 0, -2.4
    elif nm.startswith("Module_"):              # inside the module outline
        rx, ry = (len(fpd["pads"]) - 1) * 2.54 / 2, 10.0
    elif nm.startswith("MeanWell_LDD"):         # inside the driver outline
        rx, ry = 3.81, 8.9
    elif nm.startswith("C_Disc"):               # v1.4: inside the outline, between the pads (value centred above)
        rx, ry, rj = 2.54, 0, ""
    elif nm == "R_Axial_P10.16mm":             # v1.4: inside the body (value centred above)
        rx, ry, rj = 5.08, 0, ""
    elif nm == "R_Axial_P10.16mm_AlongY":      # inside the body, reading up (value in the lower half)
        rx, ry, rj = 0, 3.6, ""
    elif nm == "PinHeader_1x04_P2.54mm":         # under the header, right of its name
        rx, ry, rj = 8.3, 2.6, "left"
    elif nm.startswith("CP_Radial"):            # inside the can, under the pads (value centred above)
        rx, ry, rj = 2.5, 2.9, ""
    elif nm.endswith("_Horizontal") and nm.startswith("Pin"):   # v1.4: centred above the socket's outline
        rx, ry, rj = -5.5, -2.2, ""
    elif nm.endswith("_Down"):                  # inside the block, under the screws (name above, outside)
        rx, ry = 2.5, 4.6
    elif nm.endswith(("_Right", "_Left")):      # under the block
        rx, ry = fpd["crt"][0] + 1.5, fpd["crt"][3] + 0.9
    elif nm.startswith("Fuse_TR5"):              # inside the socket outline, under the pads
        rx, ry = 0, 3.0
    elif nm.endswith("_Horizontal"):            # inside the holder outline, between the two clips
        rx, ry = 4.95, 1.7
    elif nm.startswith("Fuseholder_"):
        rx, ry = 1.7, 4.95
    elif nm.startswith("TO-92"):                # top left, above the outline's arc (type reads up on its right)
        rx, ry, rj = 1.2, -3.6, "right"
    elif nm.startswith("JST_XH"):               # under the socket
        rx, ry = 3.75, fpd["crt"][3] + 0.9
    elif nm.startswith("PinHeader"):            # to the right of the connector (left edge is the board edge)
        rx, ry, rj = fpd["crt"][2] + 0.2, 0, "left"
    elif nm.startswith("MountingHole") and p["ref"] == "H1":   # right of the hole (C3's value sits under it)
        rx, ry, rj = 3.4, 0, "left"
    elif nm.startswith("MountingHole"):
        rx, ry = 0, (4.4 if p["pcb"][1] < BOARD_H / 2 else -4.4)
    jst = f' (justify {rj})' if rj else ''
    _ra, _rs = (90, 0.8) if nm in ("R_Axial_P10.16mm_AlongY", "C_Disc_P5.08mm_AlongY") else ((0, 0.8) if nm in ("R_Axial_P10.16mm", "C_Disc_P5.08mm") else (0, 0.9))
    pcb.append(f'    (property "Reference" {q(NEWREF[p["ref"]])} (at {f(rx)} {f(ry)} {_ra}) (layer "F.SilkS") (uuid {q(U())}) (effects (font (size {_rs} {_rs}) (thickness {_rs * 0.155:.3f})){jst}))')
    pcb.append(f'    (property "Value" {q(p["val"])} (at 0 {f(fpd["crt"][3] + 1)} 0) (layer "F.Fab") (uuid {q(U())}) (effects (font (size 1 1) (thickness 0.15))))')
    # what the part is (inside its outline) and capacitor values (beside it)
    LAB = {"Arduino_Nano_ESP32_Socket": [("ARDUINO", 7.62, 16.4, 1.0, ""), ("NANO ESP32", 7.62, 18.0, 1.0, ""), ("SOUND CONTROLLER", 7.62, 19.6, 0.8, "")],
           "Module_PCM5102A_Purple": [("DAC", -16.5, -7.1, 0.8, ""), ("PCM5102A", -16.5, -5.6, 0.8, ""), ("JACK ^", -26.0, -15.6, 0.8, "")],
           "Module_Adafruit_MAX9744_Header": [("AMPLIFIER", 27.0, 16.4, 1.0, ""), ("ADAFRUIT MAX9744", 27.0, 18.2, 0.8, ""),
                                              ("plugs in on its 14-pin header", 27.0, 19.8, 0.8, ""),
                                              ("< AUDIO IN (DAC jack)", 1.2, 40.64 - 16.891, 0.8, "left"),
                                              ("SPEAKER L >", 46.0, 40.64 - 25.4, 0.8, "right"), ("SPEAKER R >", 46.0, 40.64 - 15.748, 0.8, "right")]
                                             + [(t, 26.67 - 6.5 * 2.54 + i * 2.54, 40.64 - 2.54 - 3.7, 0.8, "", 90) for i, t in enumerate(
                                                 ["RIN", "LIN", "AGND", "SDA", "SCL", "Vi2c", "SHDN", "MUTE", "SYNCO", "SYNC", "AD1", "AD2", "GND", "VDD"])],
           "R_Axial_P10.16mm": [(p["val"], 5.08, -1.85, 0.8, "")],
           "R_Axial_P10.16mm_AlongY": [(p["val"], 0, 6.6, 0.8, "", 90)],
           "L_Radial_WE-TI_5075_P2.50mm": [("1uH", 1.25, 2.0, 0.8, "")],
           "C_Disc_P5.08mm_AlongY": [(p["val"], 0, -2.0, 0.8, "")],
           "TO-92_Inline_Wide": [(p["val"], 7.6, -0.1, 0.8, "", 90)],
           "MeanWell_LDD-L_Pin": [("LED DRIVER", 3.81, 11.0, 0.8, ""), ("LDD-350L", 3.81, 12.4, 0.8, "")],
           "Module_Adafruit_microSD_254": [("microSD", 16.5, 7.6, 0.8, ""), ("ADAFRUIT 254", 16.5, 9.1, 0.8, ""), ("CARD >", 25.6, 12.6, 0.8, "")],
           "CP_Radial_D10.0mm_P5.00mm": [(p["val"], 2.5, -5.9, 0.8, ""), ("+", -1.0, -2.6, 0.9, "")],
           "CP_Radial_D10.0mm_P5.00mm_PlusRight": [(p["val"], 2.5, -5.9, 0.8, ""), ("+", 6.0, -2.6, 0.9, "")],
           "C_Disc_P5.08mm": [(p["val"], 2.54, -2.3, 0.8, "")]}
    for lab in LAB.get(p["fp"], []):
        lt, lx, ly, ls, lj = lab[:5]; la = lab[5] if len(lab) > 5 else 0
        pcb.append(f'    (fp_text user {q(lt)} (at {f(lx)} {f(ly)} {la}) (layer "F.SilkS") (uuid {q(U())}) (effects (font (size {f(ls)} {f(ls)}) (thickness {f(ls * 0.15)}))' + (f' (justify {lj})' if lj else '') + '))')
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
# cable-tie slots for the DAC module (it has no mounting holes): one above and one below the module,
# centred 9 mm from its left edge. 3.2 x 1.4 mm with round ends, for a tie up to ~2.8 mm wide.
TIE_SLOTS = [(57.85, 28.6), (57.85, 52.2)]   # by the DAC's jack end; J1 stands right above the top one
def slot(cx, cy, L=3.2, W=1.4):
    r = W / 2; xa, xb = cx - L / 2 + r, cx + L / 2 - r
    E = '(stroke (width 0.1) (type default)) (layer "Edge.Cuts")'
    pcb.append(f'  (gr_line (start {f(OX + xa)} {f(OY + cy - r)}) (end {f(OX + xb)} {f(OY + cy - r)}) {E} (uuid {q(U())}))')
    pcb.append(f'  (gr_line (start {f(OX + xa)} {f(OY + cy + r)}) (end {f(OX + xb)} {f(OY + cy + r)}) {E} (uuid {q(U())}))')
    pcb.append(f'  (gr_arc (start {f(OX + xb)} {f(OY + cy - r)}) (mid {f(OX + xb + r)} {f(OY + cy)}) (end {f(OX + xb)} {f(OY + cy + r)}) {E} (uuid {q(U())}))')
    pcb.append(f'  (gr_arc (start {f(OX + xa)} {f(OY + cy + r)}) (mid {f(OX + xa - r)} {f(OY + cy)}) (end {f(OX + xa)} {f(OY + cy - r)}) {E} (uuid {q(U())}))')
for cx, cy in TIE_SLOTS:
    slot(cx, cy)


# silkscreen labels
def silk(text, x, y, size=1.0, just="left", mirror=False, angle=0):
    pcb.append(f'  (gr_text {q(text)} (at {f(OX + x)} {f(OY + y)} {angle}) (layer "F.SilkS") (uuid {q(U())}) (effects (font (size {f(size)} {f(size)}) (thickness {f(size * 0.15)}))' + (f' (justify {just})' if just else '') + '))')

def silk_back(text, x, y, size=1.0):
    pcb.append(f'  (gr_text {q(text)} (at {f(OX + x)} {f(OY + y)} 0) (layer "B.SilkS") (uuid {q(U())}) (effects (font (size {f(size)} {f(size)}) (thickness {f(size * 0.15)})) (justify mirror)))')

# v1.4: board title right of the DAC, under the app's loco (same drawing as the main board)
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
    import math as _m
    circ(96, 131, 17, False); circ(206, 131, 17, False)            # wheels: outline only, the frame hides their tops
    rect(26, 96, 274, 136, True)                                    # frame
    rect(8, 103, 26, 115, True); rect(274, 103, 292, 115, True)     # buffer beams
    rect(28, 4, 132, 96, False)                                     # cab
    rect(23, -3, 137, 6, True)                                      # cab roof
    rect(40, 17, 66, 57, False)                                     # door window
    rect(78, 14, 126, 60, False)                                    # front windows,
    pcb.append(f'  (gr_line (start {f(X(102))} {f(Y(14))}) (end {f(X(102))} {f(Y(60))}) (stroke (width {sw}) (type solid)) '
               f'(layer "F.SilkS") (uuid {q(U())}))')                # split by a bar (a line: KiCad drops 2-point polygons)
    poly([(132, 42), (258, 42), (268, 52), (268, 96), (132, 96)], False)  # hood, rounded nose
    poly([(178, 42)] + [(190 - 12 * _m.cos(a / 8 * _m.pi), 36 - 12 * _m.sin(a / 8 * _m.pi)) for a in range(9)] + [(202, 42)], True)
    rect(228, 12, 239, 42, True); rect(226, 11, 241, 15, True)      # exhaust stack and cap
    circ(263, 60, 5, False)                                         # headlamp
# loco and name centred in the gap between the microSD (above), the amplifier (below), the DAC (left) and the board edge
loco_silk(91.20 - 6.25, 34.78, 12.5)
silk("araTrain", 91.20, 44.28, 2.2, "", mirror=False)
silk("sound v1.4", 91.20, 47.28, 1.15, "", mirror=False)
# licence along the bottom edge, centred under the amplifier
silk("open source - MIT / CERN-OHL-P", 64.17, 97.7, 0.8, "", mirror=False)
# function labels outside the parts
def box(ref):
    p = next(p for p in P if p["ref"] == ref); c = FP[p["fp"]]["crt"]; x, y = p["pcb"]
    return x + c[0], y + c[1], x + c[2], y + c[3]

_j = next(p for p in P if p["ref"] == "J4"); _bx, _by = _j["pcb"]
silk("I2C (CABLE)", _bx + 3.81, _by + 2.6, 0.8, "", mirror=False)   # name under the header
x1, y1, x2, y2 = box("J1")
silk("FROM MAIN BOARD", 6.3, y2 + 1.0, 0.8, "")
# outline round the Aux 2 lamp circuit (fuse, driver, transistor and its resistors), like the main board's lamp cells;
# the terminal J2 sits outside it, with its name above
for _a, _b in (((13.6, 49.8), (36.3, 49.8)), ((36.3, 49.8), (36.3, 85.6)), ((36.3, 85.6), (13.6, 85.6)), ((13.6, 85.6), (13.6, 49.8))):
    pcb.append(f'  (gr_line (start {f(OX + _a[0])} {f(OY + _a[1])}) (end {f(OX + _b[0])} {f(OY + _b[1])}) '
               f'(stroke (width 0.15) (type solid)) (layer "F.SilkS") (uuid {q(U())}))')
x1, y1, x2, y2 = box("F1")                    # under the fuse holder, tucked up against it
silk("LED 4 500mA", (x1 + x2) / 2, y2 + 0.3, 0.8, "")
x1, y1, x2, y2 = box("J2")                    # above the terminal, outside it (like the main board's bottom row)
silk("LED 4", (x1 + x2) / 2, y1 - 0.7, 0.8, "")
PINLAB = {"J2": ["+", "-"]}
for p in P:
    if p["ref"] not in PINLAB:
        continue
    fpd = FP[p["fp"]]; bx, by = p["pcb"]
    for (num, px, py, *_), txt in zip(fpd["pads"], PINLAB[p["ref"]]):
        silk(txt, bx + px, by + py - 2.4, 0.8, "", mirror=False)
J1LAB = ["GND", "GND", "12V", "12V", "SDA", "GND", "SCL", "GND"]
for p in P:
    if p["ref"] == "J1":
        bx, by = p["pcb"]
        for i, txt in enumerate(J1LAB):
            silk(txt, bx + 1.5, by + i * 2.54, 0.8, "left", mirror=False)
for i, t in enumerate(["GND", "3V3", "SDA", "SCL"]):
    silk(t, _bx + 2.54 * i, _by - 2.3, 0.8, "", mirror=False)     # pin labels above each pin
for i, t in enumerate(["SCK", "BCK", "DIN", "LCK", "GND", "VIN"]):          # DAC header, beside each pin
    silk(t, 79.9 - 1.6, 46.75 - 2.54 * i, 0.8, "right", mirror=False)
for i, t in enumerate(["5V", "3V", "GND", "CLK", "DO", "DI", "CS", "CD"]):     # microSD header, beside each pin
    silk(t, 61.2 + 1.6, 6.31 + 2.54 * i, 0.8, "left", mirror=False)
silk("USB", 32.9, 2.0, 0.9, "", mirror=False)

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
    sch.append(f'    (property "Description" {q(p["descr"])} (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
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

notes = [  # printed references (see NEWREF)
         "araTrain sound board - plugs into the main board's right edge (J2 <- main J5), or runs on a cable.",
         "Every connection is made by matching net labels on the pins.",
         "M2: purple PCM5102A module (SCK BCK DIN LCK GND VIN); SCK is tied to GND, VIN from the sound Nano's 3.3 V.",
         "M1: Adafruit 254 microSD breakout (5V 3V GND CLK DO DI CS CD); its regulator takes 3.3-6 V on the 5V pin.",
         "J1 is only for cable use (I2C). On a cable, bring 12 V in on J2 pins 3/4. The MAX9744 amplifier (M3) plugs into a 14-way socket (12 V, GND, its own I2C bus from the sound Nano: A0 SDA, A1 SCL, D2 SHDN), positioned from Adafruit's board file. Speakers connect straight to its own Left / Right terminals."]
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
                             pcb_color="rgba(0, 0, 0, 0.000)", schematic_color="rgba(0, 0, 0, 0.000)")
                        for nm, cl, tw in (("Power", 0.5, 1.0), ("Supply12V", 0.5, 3.0))],
                        "netclass_assignments": None,
                        "netclass_patterns": [{"netclass": "Power", "pattern": pat} for pat in ("GND", "+12V_A2", "LED_A2*")]
                                             + [{"netclass": "Supply12V", "pattern": pat} for pat in ("+12V", "+12V_RAW", "+12V_OUT", "SPK*")],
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
                 "R_Axial_P10.16mm": "1/4 W metal film", "R_Axial_P10.16mm_AlongY": "1/4 W metal film, 10.16 mm lead spacing", "C_Disc_P5.08mm": "Ceramic, 50 V", "C_Disc_P5.08mm_AlongY": "Ceramic, 50 V",
                 "PinHeader_1x04_P2.54mm": "Male header", "PinSocket_1x08_P2.54mm_Horizontal": "Molex C-Grid III right-angle board-to-board receptacle, single row, 8 circuits (mates with the main board J5)", "CP_Radial_D10.0mm_P5.00mm": "Electrolytic, 25 V or more, 10 mm diameter, 5 mm lead spacing", "CP_Radial_D10.0mm_P5.00mm_PlusRight": "Electrolytic, 25 V or more, 10 mm diameter, 5 mm lead spacing (+ lead on the right)", "Module_PCM5102A_Purple": "Purple PCM5102A I2S DAC module, plus a 6-way 2.54 mm female header", "Module_Adafruit_microSD_254": "Adafruit 254 microSD breakout, plus an 8-way 2.54 mm female header",  "JST_XH_B4B-XH-A_1x04_P2.50mm": "JST B4B-XH-A (optional, fit instead of or as well as the pin header)", "Fuse_TR5_Socket_P5.08mm": "TR5 fuse, 500 mA time-lag (e.g. Littelfuse 372 series), in a Littelfuse 560-series socket (5.08 mm pitch)", "Fuseholder_Mini_Blade_Keystone_3568": "Mini blade (ATM) fuse, rating as in Value, in a Keystone 3568 holder", "Fuseholder_Mini_Blade_Keystone_3568_Horizontal": "Mini blade (ATM) fuse, rating as in Value, in a Keystone 3568 holder (same part, placed lying along the board)", "MountingHole_3.2mm_M3": "M3 standoffs"}
    for (val, fp), refs in sorted(bom.items(), key=lambda kv: kv[1][0]):
        nt = notes_for.get(fp, "5.0 mm pitch screw terminal" if fp.startswith("Terminal") else "")
        fh.write(f'{len(refs)},"{" ".join(refs)}",{val},{fp},"{nt}"\n')

json.dump(dict(parts=P, nets=NETS, sch_nets=sch_nets, board=(BOARD_W, BOARD_H)), open("/home/claude/pcb/design_sound.json", "w"), indent=1, default=str)
print("parts", len(P), "nets", len(NETS))
