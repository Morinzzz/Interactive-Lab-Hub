"""Draws the step-by-step assembly pictures in guide/."""

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import mimo_body as B
import render as R

HERE = Path(__file__).resolve().parent
OUT = HERE / "guide"

BG = np.array([0.965, 0.962, 0.955])
NEW = (0.96, 0.52, 0.16)
BASE_C = (0.86, 0.79, 0.68)
HEAD_C = (0.78, 0.66, 0.55)
SERVO_C = (0.27, 0.47, 0.86)
HORN_C = (0.72, 0.74, 0.78)
KIT_CABLE = (0.25, 0.45, 0.85)
WHITE_C = (0.93, 0.93, 0.93)
ROLL_C = (0.90, 0.90, 0.86)
SCREEN_C = (0.09, 0.09, 0.10)
SENSOR_C = (0.58, 0.36, 0.74)
CABLE_C = (0.20, 0.20, 0.22)
MUG_C = (0.62, 0.74, 0.78)

ARROW = (214, 64, 38)
INK = (34, 32, 30)
FONT = "/System/Library/Fonts/Avenir Next.ttc"


def font(size, bold=True):
    try:
        return ImageFont.truetype(FONT, size, index=2 if bold else 5)
    except OSError:
        return ImageFont.load_default(size=size)


def verts(m):
    return np.asarray(m.to_mesh().vert_properties)[:, :3].astype(np.float64)


class Shot:
    def __init__(self, items, az, el, size=(1200, 820), fit=None, pad=70, face=None, ss=2):
        self.items = [(m, c) for m, c in items if not m.is_empty()]
        W, H = size[0] * ss, size[1] * ss
        self.ss, self.size = ss, size
        azr, elr = math.radians(az), math.radians(el)
        cam = np.array([math.sin(azr) * math.cos(elr), -math.cos(azr) * math.cos(elr), math.sin(elr)])
        right = np.cross(-cam, [0.0, 0.0, 1.0])
        right /= np.linalg.norm(right)
        up = np.cross(right, -cam)
        light = cam + 0.7 * up + 0.5 * right
        light /= np.linalg.norm(light)

        meshes = [R.arrays(m) for m, _ in self.items]
        if fit is None:
            pts = np.vstack([v for v, _ in meshes])
        else:
            pts = np.vstack([verts(f) if hasattr(f, "to_mesh") else np.atleast_2d(np.asarray(f, float)) for f in fit])
        X, Y = pts @ right, pts @ up
        p = pad * ss
        s = min((W - 2 * p) / (X.max() - X.min()), (H - 2 * p) / (Y.max() - Y.min()))
        ox = (W - s * (X.max() - X.min())) / 2 - s * X.min()
        oy = (H - s * (Y.max() - Y.min())) / 2 - s * Y.min()
        self.right, self.up, self.cam, self.s, self.ox, self.oy, self.H = right, up, cam, s, ox, oy, H

        zbuf = np.full((H, W), -np.inf)
        img = np.ones((H, W, 3)) * BG
        ids = np.zeros((H, W), dtype=np.int32)
        for ident, ((v, t), (_, color)) in enumerate(zip(meshes, self.items), start=1):
            color = np.array(color)
            px = v @ right * s + ox
            py = H - (v @ up * s + oy)
            pd = v @ cam
            a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
            n = np.cross(b - a, c - a)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            facing = n @ cam > 1e-6
            shade = 0.38 + 0.62 * np.clip(n @ light, 0, 1)
            for k in np.nonzero(facing)[0]:
                i0, i1, i2 = t[k]
                x0, y0, x1, y1, x2, y2 = px[i0], py[i0], px[i1], py[i1], px[i2], py[i2]
                xa, xb = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, W - 1)
                ya, yb = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, H - 1)
                if xa > xb or ya > yb:
                    continue
                area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
                if abs(area) < 1e-9:
                    continue
                gx, gy = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
                w0 = ((x1 - gx) * (y2 - gy) - (x2 - gx) * (y1 - gy)) / area
                w1 = ((x2 - gx) * (y0 - gy) - (x0 - gx) * (y2 - gy)) / area
                w2 = 1 - w0 - w1
                inside = (w0 >= -1e-7) & (w1 >= -1e-7) & (w2 >= -1e-7)
                if not inside.any():
                    continue
                d = w0 * pd[i0] + w1 * pd[i1] + w2 * pd[i2]
                zs = zbuf[ya:yb + 1, xa:xb + 1]
                upd = inside & (d > zs)
                zs[upd] = d[upd]
                img[ya:yb + 1, xa:xb + 1][upd] = color * shade[k]
                ids[ya:yb + 1, xa:xb + 1][upd] = ident

        if face is not None:
            R.draw_face(img, ids, zbuf, face[0] + 1, face[1], right, up, cam, s, ox, oy, H)

        edge = np.zeros((H, W), bool)
        for dy, dx in ((0, 1), (1, 0)):
            a_id, b_id = ids[: H - dy, : W - dx], ids[dy:, dx:]
            a_z, b_z = zbuf[: H - dy, : W - dx], zbuf[dy:, dx:]
            with np.errstate(invalid="ignore"):
                jump = (a_id != b_id) | (np.abs(np.nan_to_num(a_z - b_z, posinf=99, neginf=99)) > 3.0)
            edge[: H - dy, : W - dx] |= jump
        thick = edge.copy()
        thick[1:, :] |= edge[:-1, :]
        thick[:, 1:] |= edge[:, :-1]
        img[thick] = img[thick] * 0.30

        big = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
        self.img = big.resize(size, Image.LANCZOS)
        self.draw = ImageDraw.Draw(self.img)

    def xy(self, p):
        p = np.asarray(p, float)
        return ((p @ self.right * self.s + self.ox) / self.ss, (self.H - (p @ self.up * self.s + self.oy)) / self.ss)

    def arrow(self, p0, p1, width=9, head=26):
        (x0, y0), (x1, y1) = self.xy(p0), self.xy(p1)
        self.arrow2d(x0, y0, x1, y1, width, head)

    def arrow2d(self, x0, y0, x1, y1, width=9, head=26):
        d = math.hypot(x1 - x0, y1 - y0)
        if d < 1:
            return
        ux, uy = (x1 - x0) / d, (y1 - y0) / d
        bx, by = x1 - ux * head, y1 - uy * head
        tip = [(x1, y1), (bx - uy * head * 0.62, by + ux * head * 0.62), (bx + uy * head * 0.62, by - ux * head * 0.62)]
        for col, extra in (((255, 255, 255), 6), (ARROW, 0)):
            self.draw.line([(x0, y0), (bx + ux * 2, by + uy * 2)], fill=col, width=width + extra)
            if extra:
                self.draw.polygon(tip, fill=col, outline=col, width=extra)
            else:
                self.draw.polygon(tip, fill=col)

    def curved(self, center, r, a0, a1, width=9):
        cx, cy = self.xy(center)
        steps = 24
        pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
                cy - r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]
        for col, extra in (((255, 255, 255), 6), (ARROW, 0)):
            self.draw.line(pts[:-2], fill=col, width=width + extra, joint="curve")
        (xa, ya), (xb, yb) = pts[-3], pts[-1]
        self.arrow2d(xa, ya, xb, yb, width, 26)

    def dashed(self, p0, p1, dash=10, gap=8, width=3):
        (x0, y0), (x1, y1) = self.xy(p0), self.xy(p1)
        d = math.hypot(x1 - x0, y1 - y0)
        n = int(d // (dash + gap)) + 1
        for i in range(n):
            a, b = i * (dash + gap) / d, min((i * (dash + gap) + dash) / d, 1.0)
            self.draw.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)],
                           fill=ARROW, width=width)

    def label(self, p, text, dx, dy, size=27, dot=True):
        x, y = self.xy(p)
        f = font(size)
        lines = text.split("\n")
        widths = [self.draw.textlength(t, font=f) for t in lines]
        lh = size * 1.25
        bw, bh = max(widths) + 28, lh * len(lines) + 16
        tx, ty = x + dx, y + dy
        bx0 = tx - bw / 2
        by0 = ty - bh / 2
        W, H = self.size
        bx0 = min(max(bx0, 8), W - bw - 8)
        by0 = min(max(by0, 8), H - bh - 8)
        cx, cy = bx0 + bw / 2, by0 + bh / 2
        if dot:
            self.draw.line([(x, y), (cx, cy)], fill=INK, width=3)
            self.draw.ellipse([x - 7, y - 7, x + 7, y + 7], fill=INK, outline=(255, 255, 255), width=2)
        self.draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=10, fill=(255, 255, 255),
                                    outline=INK, width=3)
        for i, t in enumerate(lines):
            self.draw.text((bx0 + 14, by0 + 8 + i * lh), t, fill=INK, font=f)

    def save(self, name):
        OUT.mkdir(exist_ok=True)
        path = OUT / name
        self.img.save(path, optimize=True)
        print("  wrote", path.relative_to(HERE))
        return path


def servo_with_shaft():
    shaft_top = B.HORN_TOP - B.PH_FLOOR
    body_top = B.TAB_TOP + 4.5
    s = B.servo_model()
    s = s - B.cyl(0, 0, 6.5, body_top + 0.01, 40)
    tower = B.cyl(0, 0, 5.9, body_top - 0.01, shaft_top - 2.5)
    shaft = B.cyl(0, 0, 2.4, shaft_top - 2.51, shaft_top - 0.3, segs=48) + \
        B.cyl(0, 0, 2.4, shaft_top - 0.31, shaft_top, r_top=2.1, segs=48)
    return s + tower, shaft


def flip(m):
    return m.rotate((180, 0, 0))


def flip_pt(p):
    return (p[0], -p[1], -p[2])


def mug():
    top = -B.BASE_TOP
    return B.cyl(0, 0, 41, top - 48, top) - B.cyl(0, 0, 37, top - 45, top + 1)


def sensor_board():
    return R.sensor_board()


def screen_frame(lift=0.0, tilt=0.0, back=True):
    t = B.SCREEN_T
    v0 = (B.GAP - t - 0.02) if back else 0.02
    local = B.box(-B.SCREEN_W / 2, B.SCREEN_W / 2, v0, v0 + t, 0.05 + lift, B.SCREEN_H + lift)
    if tilt:
        local = local.rotate((tilt, 0, 0))
    return B.lean(local)


def small_part_spots():
    items = [B.roller_local().translate(((i % 6) * 9.0, (i // 6) * 9.0, 0)) for i in range(12)]
    for k, pin in enumerate(B.lock_pins()):
        items.append(B.on_bed(pin).translate((60 + k * 14, 10, 0)))
    for i in range(4):
        items.append(B.horn_peg_local().translate((i * 8.0, -10.0, 0)))
    long_len = 0
    for k, pin in enumerate(B.servo_pins()):
        flat = B.on_bed(pin)
        x0, y0, _, x1, y1, _ = flat.bounding_box()
        long_len = x1 - x0
        items.append(flat.translate((-x0 - 5, -25 - k * 14 - y0, 0)))
    x0, y0, z0, x1, y1, z1 = B.union(items).bounding_box()
    sx, sy, sz = -(x0 + x1) / 2, -(y0 + y1) / 2, -z0
    spot = lambda x, y, z: (x + sx, y + sy, z + sz)
    return {"rollers": spot(22.5, 9.0, B.ROLLER_L), "lock": spot(74, 10, B.KEY_T),
            "pegs": spot(12, -10, 9.0), "servo": spot(-5 + long_len * 0.6, -39 + 3, B.KEY_T)}


def main():
    for old in OUT.glob("*.png") if OUT.exists() else []:
        old.unlink()
    base, head, coupler, bar = B.base(), B.head(), B.coupler(arm=True), B.top_bar()
    cage, rollers = B.roller_cage(), B.rollers()
    servo = B.servo_model()
    lock = B.union(B.lock_pins())
    spins = B.union(B.servo_pins())
    horn = B.printed_horn(B.HORN_HOLES[2])
    servo_in, shaft = servo_with_shaft()
    screen = screen_frame()
    sensor = sensor_board()
    cables = B.cables()
    center = B.cyl(0, 0, 44, B.RACE_FLOOR - 4, 22)
    base_set = [(base, BASE_C), (spins, BASE_C)]

    printed = B.print_orientations({"base": base, "head": head, "coupler": coupler, "roller_cage": cage})
    printed["horn_set"] = B.horn_set()
    spots = {"head": (0, 0), "base": (215, 10), "top_bar": (-40, -150), "coupler": (110, -150),
             "roller_cage": (190, -150), "small_parts": (300, -175), "horn_set": (345, -60)}
    items, centers = [], {}
    for name, (x, y) in spots.items():
        m = printed[name]
        if name == "head":
            m = head.translate((0, 0, -head.bounding_box()[2]))
        x0, y0, z0, x1, y1, z1 = m.bounding_box()
        m = m.translate((x - (x0 + x1) / 2, y - (y0 + y1) / 2, 0))
        items.append((m, HEAD_C if name != "base" else BASE_C))
        bb = m.bounding_box()
        centers[name] = ((bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, bb[5])
    s = Shot(items, -18, 38, size=(1300, 900), pad=80)
    s.label((spots["head"][0], spots["head"][1] - B.PED_D / 2, B.PED_H * 0.6), "head", -40, -330)
    s.label(centers["base"], "base", 40, -70)
    s.label(centers["top_bar"], "top bar", -30, 90)
    s.label(centers["coupler"], "coupler", -20, 100)
    s.label(centers["roller_cage"], "roller ring", 40, 110)
    s.label(centers["small_parts"], "small parts", 60, 120)
    s.label(centers["horn_set"], "horn set", 40, -110)
    s.save("0_parts.png")

    sp = printed["small_parts"]
    s = Shot([(sp, HEAD_C)], -10, 55, size=(1200, 760), pad=110)
    ss = small_part_spots()
    s.label(ss["rollers"], "12 rollers (2 spare)", 0, -150)
    s.label(ss["lock"], "2 lock pins (short)", 60, -110)
    s.label(ss["pegs"], "4 horn pegs\n(not needed)", -150, 70)
    s.label(ss["servo"], "2 servo pins (long)", 40, 100)
    s.save("0b_small_parts.png")

    hs = printed["horn_set"]
    pieces = sorted(hs.decompose(), key=lambda m: (round(m.bounding_box()[1]), m.bounding_box()[0]))
    mid = [((m.bounding_box()[0] + m.bounding_box()[3]) / 2, (m.bounding_box()[1] + m.bounding_box()[4]) / 2,
            m.bounding_box()[5]) for m in pieces]
    s = Shot([(hs, NEW)], 0, 58, size=(1200, 760), pad=120)
    top_row = mid[6:]
    s.label((top_row[0][0], top_row[0][1] + 9, top_row[0][2]), "1 notch = biggest hole", 40, -95)
    s.label((top_row[5][0], top_row[5][1] + 9, top_row[5][2]), "6 notches = smallest hole", -40, -95)
    s.label((mid[2][0], mid[2][1] - 9, mid[2][2]), "front row: the same 6 sizes again (spares)", 60, 80)
    s.save("0c_horn_set.png")

    fb, fservo, fsp = flip(base), flip(servo), flip(spins)
    lift = 42
    lifted = fservo.translate((0, 0, lift))
    s = Shot([(fb, BASE_C), (mug(), MUG_C), (lifted, SERVO_C)], -35, 38, size=(1200, 860), fit=[fb, lifted], pad=60)
    tab_z = -(B.TAB_TOP - B.SERVO_TAB_T)
    for x in (-6.1, 6.1):
        for y in (-B.BODY_Y - 32.5 / 2, -B.BODY_Y + 32.5 / 2):
            s.dashed((x, y, tab_z + lift), (x, y, tab_z))
    s.arrow((0, -B.BODY_Y, -B.BASE_BOT + lift + 28), (0, -B.BODY_Y, -B.BASE_BOT + lift + 2))
    s.label((0, 0, tab_z + lift - 10), "servo (from the kit): shaft end\ntoward the FRONT, away from the notch", -300, -40)
    s.label(flip_pt((0, B.BASE_D / 2 - 5, B.BASE_TOP - 10)), "cable notch = BACK", -40, 110)
    s.label((-23.5, -33.6, -38), "base upside down on a mug", -330, 10)
    s.save("1_servo_in.png")

    pins_out = fsp.translate((-95, 0, 0))
    fcable = flip(cables[2])
    s = Shot([(fb, BASE_C), (mug(), MUG_C), (fservo, SERVO_C), (fcable, CABLE_C), (pins_out, NEW)], -35, 38,
             size=(1200, 820), fit=[fb, pins_out], pad=50)
    z = -(B.TAB_TOP - B.SERVO_TAB_T - 0.3 - B.KEY_T / 2)
    for sgn in (-1, 1):
        y = -(B.BODY_Y + sgn * B.SERVO_PIN_Y)
        s.arrow((-150, y, z + 12), (-B.BASE_W / 2 - 4, y, z + 12))
    s.label((-160, -(B.BODY_Y - B.SERVO_PIN_Y), z), "slide both pins in all the way,\nuntil they click", 120, -150)
    s.label(flip_pt((16, 30, B.BASE_BOT + 3)), "servo cable goes in this groove", 120, -60)
    s.save("1b_servo_pins.png")

    up = 26
    hup = horn.translate((0, 0, up))
    s = Shot(base_set + [(servo_in, SERVO_C), (shaft, HORN_C), (hup, NEW)], -25, 52, size=(1200, 820),
             fit=[center, hup], pad=40)
    for x in (-15, 15):
        s.arrow((x, 0, up - 3), (x, 0, 1))
    s.label((9, 0, up), "printed horn: arm pointing\nleft and right", 260, -40)
    s.label((0, 0, B.HORN_TOP - B.PH_FLOOR), "servo shaft (metal teeth)", -280, 60)
    s.label((-9, 0, up), "push straight down\nuntil it stops", -260, -110)
    s.save("3_horn.png")

    cu = 24
    cup = coupler.translate((0, 0, cu))
    s = Shot(base_set + [(servo_in, SERVO_C), (horn, HEAD_C), (cup, NEW)], -25, 48, size=(1200, 820),
             fit=[center, cup], pad=40)
    for x in (-15, 15):
        s.arrow((x, 0, cu + 2), (x, 0, 3))
    s.label((0, -B.PIN_Y, cu + B.COUPLER_T + B.PIN_H), "one pin FRONT", -250, -10)
    s.label((0, B.PIN_Y, cu + B.COUPLER_T + B.PIN_H), "one pin BACK", 200, -40)
    s.label((-11, 0, cu - 2), "the groove underneath\ngoes over the horn's arm", -260, 150)
    s.save("4_coupler.png")

    one = B.roller_local().translate((0, 0, -B.ROLLER_L / 2)).rotate((0, 90, 0)).translate(
        (B.ROLLER_R, 0, B.RACE_FLOOR + B.ROLLER_D / 2))
    empty = (288, 324)
    floating = B.union([one.rotate((0, 0, a)).translate((0, 0, 22)) for a in empty])
    sitting = B.union([one.rotate((0, 0, i * 36)) for i in range(10) if i * 36 not in empty])
    s = Shot(base_set + [(servo_in, SERVO_C), (horn, HEAD_C), (coupler, WHITE_C), (cage, NEW), (sitting, NEW),
                         (floating, NEW)], -25, 50, size=(1200, 860), fit=[center, floating], pad=40)
    for a in empty:
        x, y = B.ROLLER_R * math.cos(math.radians(a)), B.ROLLER_R * math.sin(math.radians(a))
        s.arrow((x, y, 17), (x, y, 1))
    s.label((-B.ROLLER_R, 0, B.RACE_FLOOR + 3), "roller ring in the groove", -170, -110)
    s.label((B.ROLLER_R * math.cos(math.radians(324)), B.ROLLER_R * math.sin(math.radians(324)), 25),
            "one roller in each pocket,\nlying on its side like a spoke", 170, -170)
    s.save("5_rollers.png")

    hu = 70
    s = Shot(base_set + [(cage, ROLL_C), (rollers, ROLL_C), (coupler, WHITE_C), (head.translate((0, 0, hu)), NEW)],
             -30, 18, size=(1200, 900), pad=50)
    s.arrow((-100, -20, hu - 4), (-100, -20, 8))
    s.arrow((100, -20, hu - 4), (100, -20, 8))
    s.label((0, -B.PED_D / 2, hu + 10), "face it forward, lower it,\nturn it a little until it drops", 0, -330)
    s.save("6_head_on.png")

    out_by = 50
    pins_back = lock.translate((0, out_by, 0))
    low = B.box(-70, 70, 0, 40, -2, 22)
    s = Shot(base_set + [(head, HEAD_C), (pins_back, NEW)], 200, 14, size=(1200, 760),
             fit=[head ^ low, pins_back], pad=60)
    for sg in (-1, 1):
        x = sg * B.KEY_X + sg * 9
        s.arrow((x, B.PED_D / 2 + out_by + 2, B.KEY_Z0 + 2), (x, B.PED_D / 2 + 2, B.KEY_Z0 + 2))
    s.label((B.KEY_X, B.PED_D / 2, B.KEY_Z0 + 2.2), "2 small holes at the\nbottom of the back", -60, -190)
    s.label((-B.KEY_X, B.PED_D / 2 + out_by + 3, B.KEY_Z0 + 2), "push both lock pins in\nuntil they click", 120, 150)
    s.save("6b_lock_pins.png")

    tilted = screen_frame(lift=30, tilt=10, back=False)
    s = Shot(base_set + [(head, HEAD_C), (lock, HEAD_C), (tilted, SCREEN_C)], -58, 14, size=(1200, 900), pad=50)
    s.arrow(B.lean_point(-B.SCREEN_W / 2 - 14, -10, 36), B.lean_point(-B.SCREEN_W / 2 - 14, -10, 4))
    s.curved(B.lean_point(0, 0, B.SCREEN_H + 30), 80, 25, 155)
    s.label(B.lean_point(0, 0, 0), "monitor: bottom edge goes in\nfront of the posts", 250, 120)
    s.label(B.lean_point(0, 0, B.SCREEN_H + 30), "then let it lean back\non the 2 posts", 260, 30)
    s.save("7_monitor.png")

    bu = 32
    bar_up = B.lean(B.top_bar_local().translate((0, 0, bu)))
    vc = (-B.WALL + 21.0) / 2 + 0.5
    w_top = B.POST_TOP + B.BAR_T
    sensor_local = B.box(-B.SENSOR_BOARD[0] / 2, B.SENSOR_BOARD[0] / 2, vc - B.SENSOR_BOARD[1] / 2,
                         vc + B.SENSOR_BOARD[1] / 2, w_top - 3.0, w_top - 1.4)
    sens_up = B.lean(sensor_local.translate((0, 0, bu + 26)))
    upper = B.lean(B.box(-110, 110, -30, 40, B.SCREEN_H - 40, B.POST_TOP + 80))
    s = Shot(base_set + [(head, HEAD_C), (screen, SCREEN_C), (bar_up, NEW), (sens_up, SENSOR_C)], -28, 30,
             size=(1200, 820), fit=[upper ^ head, bar_up, sens_up, upper ^ screen], pad=40, face=(3, 0))
    pc = (B.POST_U[0] + B.POST_U[1]) / 2
    for sg in (-1, 1):
        s.arrow(B.lean_point(sg * (pc + 18), B.GAP + 3, w_top + bu - 4), B.lean_point(sg * (pc + 18), B.GAP + 3, w_top + 2))
    s.arrow(B.lean_point(0, vc, w_top + bu + 22), B.lean_point(0, vc, w_top + bu + 4))
    s.label(B.lean_point(0, vc, w_top + bu + 26), "sensor: chip up,\nplugs to the sides", -330, -40)
    s.label(B.lean_point(pc, B.GAP + 3, B.POST_TOP + 6), "pegs on the posts", 210, 90)
    s.label(B.lean_point(-pc, -2, w_top + bu - 6), "lip goes in front\nof the screen", -60, 160)
    s.save("8_top_bar.png")

    full = base_set + [(cage, ROLL_C), (rollers, ROLL_C), (head, HEAD_C), (screen, SCREEN_C), (bar, HEAD_C),
                       (sensor, SENSOR_C), (lock, HEAD_C)]
    s = Shot(full + [(c, KIT_CABLE) for c in cables], 150, 22, size=(1200, 900), pad=50)
    s.label((0, 27, B.PED_H + 22), "push the cables through the\n8 mm opening into the hook", 280, -170)
    s.label((0, B.BASE_D / 2 - 3, B.BASE_TOP - 12), "then into the notch", 260, 40)
    s.label((0, 40, B.PED_H + 2), "leave about 3 cm of slack here", -280, 40)
    s.save("9_cables.png")

    turn = 30
    moving = [(head, HEAD_C), (screen, SCREEN_C), (bar, HEAD_C), (sensor, SENSOR_C), (lock, HEAD_C)]
    s = Shot(base_set + moving, -30, 14, size=(1200, 900), pad=50, face=(3, 0))
    s.save("10_done.png")
    s = Shot(base_set + [(m.rotate((0, 0, turn)), c) for m, c in moving], -30, 14, size=(1200, 900), pad=50,
             face=(3, turn))
    s.save("10b_turned.png")


if __name__ == "__main__":
    main()
