"""Side-by-side boards with the optional circuits overlaid in colour, and the minimum build in grey."""
import math, sys
exec(open('/tmp/chk/cmp.py').read().split("new,old,pro=")[0])
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S, M = 12, 20                      # same scale as the silkscreen renders: 12 px/mm, 20 px margin, boards at 50..150 / 40..140
X = lambda v: M + (v - 50) * S
Y = lambda v: M + (v - 40) * S

def bboxes(path):
    T = parse(open(path).read()); out = {}
    for fp in kids(T, 'footprint'):
        ref = [p[2] for p in kids(fp, 'property') if p[1] == 'Reference'][0]
        at = one(fp, 'at'); fx, fy = float(at[1]), float(at[2]); a = math.radians(-float(at[3])) if len(at) > 3 else 0
        pts = []
        for k in ('fp_line', 'fp_rect'):
            for g in kids(fp, k):
                if one(g, 'layer')[1] != 'F.CrtYd': continue
                s_, e_ = one(g, 'start'), one(g, 'end')
                for px, py in ((float(s_[1]), float(s_[2])), (float(e_[1]), float(e_[2]))):
                    pts.append((fx + px * math.cos(a) - py * math.sin(a), fy + px * math.sin(a) + py * math.cos(a)))
        if not pts:                    # no courtyard: use the pads
            for p in kids(fp, 'pad'):
                q = one(p, 'at'); px, py = float(q[1]), float(q[2]); sz = float(one(p, 'size')[1]) / 2
                cx, cy = fx + px * math.cos(a) - py * math.sin(a), fy + px * math.sin(a) + py * math.cos(a)
                pts += [(cx - sz, cy - sz), (cx + sz, cy + sz)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        out[ref] = (min(xs), min(ys), max(xs), max(ys))
    return out

def silk_regions(path, size):
    """Areas enclosed by the board's own silkscreen lines (the group boxes), found by labelling a drawing of them."""
    import numpy as np
    from scipy import ndimage
    T = parse(open(path).read()); m = Image.new('L', size, 0); dm = ImageDraw.Draw(m)
    def seg(a_, b_): dm.line([(X(a_[0]), Y(a_[1])), (X(b_[0]), Y(b_[1]))], fill=255, width=4)
    for g in kids(T, 'gr_line') + kids(T, 'gr_rect') + kids(T, 'gr_poly'):
        L = one(g, 'layer')[1]
        if L not in ('F.SilkS', 'Edge.Cuts'): continue
        if g[0] == 'gr_poly':
            pts = [(float(q[1]), float(q[2])) for q in kids(one(g, 'pts'), 'xy')]
            for k in range(len(pts)): seg(pts[k], pts[(k + 1) % len(pts)])
            continue
        a_, b_ = one(g, 'start'), one(g, 'end'); a_, b_ = (float(a_[1]), float(a_[2])), (float(b_[1]), float(b_[2]))
        if g[0] == 'gr_rect':
            for p_, q_ in (((a_[0], a_[1]), (b_[0], a_[1])), ((b_[0], a_[1]), (b_[0], b_[1])), ((b_[0], b_[1]), (a_[0], b_[1])), ((a_[0], b_[1]), (a_[0], a_[1]))): seg(p_, q_)
        else: seg(a_, b_)
    for g in kids(T, 'gr_arc'):
        if one(g, 'layer')[1] != 'Edge.Cuts': continue
        st, md, en = one(g, 'start'), one(g, 'mid'), one(g, 'end')
        dm.line([(X(float(p_[1])), Y(float(p_[2]))) for p_ in (st, md, en)], fill=255, width=4)
    lab, n = ndimage.label(np.array(m) == 0)
    sizes = np.bincount(lab.ravel())
    return lab, sizes

GREY = (160, 160, 160)
MAIN = [("Minimum build", GREY, "A1 Nano, J1 24 V in, F1 + J2 24 V out, J3 + F3 12 V in, U1 + C2 + C3 5 V, U4 + R9 + J14 SyRen 1 (motor 1), J12 e-stop",
         "A1 J1 F1 J2 J3 F3 U1 C2 C3 U4 R9 J14 J12"),
        ("LED driver 1", (199, 21, 133), "F5, U2, Q1, R12, R15, J16", "F5 U2 Q1 R12 R15 J16"),
        ("LED driver 2", (255, 99, 71), "F6, U3, Q2, R13, R16, J17", "F6 U3 Q2 R13 R16 J17"),
        ("SyRen 2 (motor 2)", (186, 85, 211), "J15, R10 (uses U4's second gate)", "J15 R10"),
        ("Relay", (30, 144, 255), "K1, Q3, R18, R19, D1, J10", "K1 Q3 R18 R19 D1 J10"),
        ("Temperature probe 1", (0, 206, 209), "J6, R2, R3, R4", "J6 R2 R3 R4"),
        ("Temperature probe 2", (64, 224, 128), "J8, R5, R6, R7", "J8 R5 R6 R7"),
        ("Wheel-speed sensor", (255, 255, 0), "J4, F2, R1, C1", "J4 F2 R1 C1"),
        ("INA228 battery monitor", (255, 105, 180), "J7, R14 (plus the I²C pull-ups)", "J7 R14"),
        ("I²C pull-ups", (240, 128, 128), "R8, R11: fit for the INA228, the I²C header or the expansion board", "R8 R11"),
        ("I²C header", (255, 165, 0), "J9 (plus the I²C pull-ups)", "J9"),
        ("Expansion board connector", (200, 200, 200), "J5, F4 (plus the I²C pull-ups)", "J5 F4"),
        ("RC receiver", (154, 205, 50), "J11, R17, D2, R20 (firmware to come)", "J11 R17 D2 R20"),
        ("DCC output", (135, 206, 250), "J13 (uses U4's third and fourth gates; firmware to come)", "J13"),
        ("DCC track driver", (210, 180, 140), "U5 DRV8871, F7, J18 (needs option 13)", "U5 F7 J18")]
SOUND = [("Minimum build", GREY, "A1 Nano, J3 socket, C1 + L1 + C4 + C8 12 V filter",
          "A1 J3 C1 L1 C4 C8"),
         ("Sound: DAC and microSD", (64, 160, 255), "M1 DAC + R1 + C2 + C3, M2 microSD + C5 + C6 + C7", "M1 R1 C2 C3 M2 C5 C6 C7"),
         ("LED V IN terminal", (244, 164, 96), "J2: the supply for LED drivers 3 to 6", "J2"),
         ("LED driver 3", (255, 120, 0), "F1, U1, Q1, R3, R8, J6", "F1 U1 Q1 R3 R8 J6"),
         ("LED driver 4", (255, 69, 0), "F2, U2, Q2, R4, R9, J7", "F2 U2 Q2 R4 R9 J7"),
         ("LED driver 5", (255, 215, 0), "F3, U3, Q3, R5, R10, J8", "F3 U3 Q3 R5 R10 J8"),
         ("LED driver 6", (220, 20, 60), "F4, U4, Q4, R6, R11, J9", "F4 U4 Q4 R6 R11 J9"),
         ("12 V OUT terminal", (0, 150, 136), "J1", "J1"),
         ("I²C cable header", (138, 43, 226), "J4: only when cabling instead of plugging into the main board", "J4"),
         ("Decoder function inputs", (50, 205, 50), "U5 PC847, R2, R7, R12, R13, J5 (firmware to come)", "U5 R2 R7 R12 R13 J5")]

def overlay(base_png, pcb, groups, num0):
    base = Image.open(base_png).convert('RGBA'); lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    bb = bboxes(pcb); badges = []
    lab, sizes = silk_regions(pcb, base.size)
    owner = {r: gi for gi, g in enumerate(groups) for r in g[3].split()}
    ctr = {r: (int(X((b[0] + b[2]) / 2)), int(Y((b[1] + b[3]) / 2))) for r, b in bb.items()}
    region = {r: lab[cy, cx] for r, (cx, cy) in ctr.items()}
    import numpy as np
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    for gi, (name, col, _, refs) in enumerate(groups):
        if gi == 0: continue                       # the minimum build is left unshaded
        refs = refs.split(); boxes = [bb[r] for r in refs]; covered = set()
        # a silkscreen box around this group's parts (and nothing else) is filled whole
        for rid in sorted({region[r] for r in refs}):
            if rid == 0 or sizes[rid] > 0.2 * lab.size or rid in edge: continue   # a line, the open board, or off the board
            held = [r for r in region if region[r] == rid]
            if not all(owner.get(r) == gi for r in held): continue
            mask = Image.fromarray(((lab == rid) * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5))
            fill = Image.new('RGBA', base.size, col + ((70,) if gi else (90,)))
            lay.paste(fill, (0, 0), mask)
            covered.update(held)
        for r in refs:
            if r in covered: continue
            x1, y1, x2, y2 = bb[r]
            r = [X(x1) - 2, Y(y1) - 2, X(x2) + 2, Y(y2) + 2]
            d.rounded_rectangle(r, radius=6, fill=col + ((70,) if gi else (90,)), outline=col + (255,), width=3)
        if gi:                          # number badge on the group's biggest part
            x1, y1, x2, y2 = max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
            cx = min(max(X((x1 + x2) / 2), X(50) + 26), X(150) - 26)   # keep the badge on the board, clear of its edge
            cy = min(max(Y((y1 + y2) / 2), Y(40) + 26), Y(140) - 26)
            badges.append((num0 + gi - 1, col, (cx, cy)))
    import numpy as np
    onboard = Image.fromarray((np.array(base.convert('L')) < 245).astype('uint8') * 255)   # keep the shading on the board
    clipped = Image.new('RGBA', base.size, (0, 0, 0, 0)); clipped.paste(lay, (0, 0), onboard); lay = clipped
    out = Image.alpha_composite(base, lay); d = ImageDraw.Draw(out)
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    for n, col, (cx, cy) in badges:
        d.ellipse([cx - 19, cy - 19, cx + 19, cy + 19], fill=col + (255,), outline=(255, 255, 255, 255), width=3)
        d.text((cx, cy), str(n), fill=(0, 0, 0, 255), font=F, anchor='mm')
    return out

SBS = Image.open('/home/claude/aratrain/hardware/boards_side_by_side.png').convert('RGB')
HW = SBS.width // 2
SBS.crop((0, 60, HW, SBS.height)).save('/tmp/sbs_main.png'); SBS.crop((HW, 60, SBS.width, SBS.height)).save('/tmp/sbs_exp.png')
a = overlay('/tmp/sbs_main.png', '/home/claude/aratrain/hardware/araTrain_Controller/araTrain_Controller.kicad_pcb', MAIN, 1)
b = overlay('/tmp/sbs_exp.png', '/home/claude/pcb/araTrain_Expansion/araTrain_Expansion.kicad_pcb', SOUND, len(MAIN))

W = a.width + b.width; LEG = 700
im = Image.new('RGB', (W, a.height + 70 + LEG), 'white'); im.paste(a, (0, 70)); im.paste(b, (a.width, 70)); d = ImageDraw.Draw(im)
FT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 21)
FN = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
d.text((a.width / 2, 35), "Main controller v3.0", fill='black', font=FT, anchor='mm')
d.text((a.width + b.width / 2, 35), "Expansion board v2.0 (optional)", fill='black', font=FT, anchor='mm')

def legend(x0, y0, groups, num0, title):
    d.text((x0, y0), title, fill='black', font=FB); y = y0 + 40
    for gi, (name, col, parts, _) in enumerate(groups):
        if gi == 0:
            d.rounded_rectangle([x0, y, x0 + 38, y + 30], radius=6, fill='white', outline=(120, 120, 120), width=2)
            d.text((x0 + 52, y + 2), name, fill='black', font=FB)
        else:
            d.ellipse([x0 + 4, y, x0 + 34, y + 30], fill=col, outline='white')
            d.text((x0 + 19, y + 15), str(num0 + gi - 1), fill='black', font=FN, anchor='mm')
            d.text((x0 + 52, y + 2), name, fill='black', font=FB)
        # wrap the parts list to the column (1180 px)
        words, line, lines, x_first = parts.split(' '), '', [], x0 + 52 + d.textlength(name, font=FB) + 12
        for w in words:
            avail = (x0 + 1180 - x_first) if not lines else (1180 - 52)
            if d.textlength((line + ' ' + w).strip(), font=FN) > avail: lines.append(line); line = w
            else: line = (line + ' ' + w).strip()
        lines.append(line)
        for k, ln in enumerate(lines):
            d.text((x_first if k == 0 else x0 + 52, y + 4 + 26 * k), ln, fill=(70, 70, 70), font=FN)
        y += 38 + 26 * (len(lines) - 1)
    return y

ytop = a.height + 70 + 25
legend(30, ytop, MAIN, 1, "Main board: unshaded parts are the minimum build, each number an option")
yb = legend(a.width + 30, ytop, SOUND, len(MAIN), "Expansion board: unshaded parts are its minimum build")
d.text((a.width + 30, yb + 20), "The expansion board needs options 9 (I²C pull-ups) and 11 (connector) on the main board.", fill=(70, 70, 70), font=FN)
d.text((a.width + 30, yb + 46), "Mounting holes H1–H4 are on every build.", fill=(70, 70, 70), font=FN)
im.save('/home/claude/aratrain/hardware/boards_build_options.png'); print(im.size)
