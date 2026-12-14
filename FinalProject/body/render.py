"""Draws the pictures of the body in renders/."""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import mimo_body as B

BG = np.array([0.96, 0.95, 0.93])
PLA = (0.93, 0.80, 0.62)
PLA2 = (0.80, 0.62, 0.48)
SCREEN = (0.08, 0.08, 0.09)
SERVO = (0.25, 0.45, 0.85)
WHITE = (0.95, 0.95, 0.95)
SENSOR = (0.60, 0.35, 0.75)


def arrays(m):
    mesh = m.to_mesh()
    return (np.asarray(mesh.vert_properties)[:, :3].astype(np.float64),
            np.asarray(mesh.tri_verts).astype(np.int64))


def rot_z(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def render(items, path, az, el, title, size=(1400, 1000), face=None):
    W, H = size
    azr, elr = math.radians(az), math.radians(el)
    cam = np.array([math.sin(azr) * math.cos(elr), -math.cos(azr) * math.cos(elr), math.sin(elr)])
    right = np.cross(-cam, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, -cam)
    light = cam + 0.7 * up + 0.5 * right
    light /= np.linalg.norm(light)

    meshes = [arrays(m) for m, _ in items]
    allv = np.vstack([v for v, _ in meshes])
    X, Y = allv @ right, allv @ up
    top_space = 70
    s = min((W - 80) / (X.max() - X.min()), (H - 80 - top_space) / (Y.max() - Y.min()))
    ox = (W - s * (X.max() - X.min())) / 2 - s * X.min()
    oy = (H - top_space - s * (Y.max() - Y.min())) / 2 - s * Y.min()

    zbuf = np.full((H, W), -np.inf)
    img = np.ones((H, W, 3)) * BG
    ids = np.zeros((H, W), dtype=np.int32)

    for ident, ((v, t), (_, color)) in enumerate(zip(meshes, items), start=1):
        color = np.array(color)
        px = v @ right * s + ox
        py = H - (v @ up * s + oy)
        pd = v @ cam
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        n = np.cross(b - a, c - a)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        facing = n @ cam > 1e-6
        shade = 0.30 + 0.70 * np.clip(n @ light, 0, 1)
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
        draw_face(img, ids, zbuf, face[0] + 1, face[1], right, up, cam, s, ox, oy, H)

    edge = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a_id, b_id = ids[: H - dy, : W - dx], ids[dy:, dx:]
        a_z, b_z = zbuf[: H - dy, : W - dx], zbuf[dy:, dx:]
        with np.errstate(invalid="ignore"):
            jump = (a_id != b_id) | (np.abs(np.nan_to_num(a_z - b_z, posinf=99, neginf=99)) > 3.0)
        edge[: H - dy, : W - dx] |= jump
    img[edge] = img[edge] * 0.35

    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    draw = ImageDraw.Draw(out)
    try:
        font = ImageFont.load_default(size=30)
    except TypeError:
        font = ImageFont.load_default()
    draw.text((30, 20), title, fill=(40, 40, 40), font=font)
    out.save(path)
    return path


def face_image(width=480, height=270):
    img = Image.new("RGB", (width, height), (22, 16, 14))
    d = ImageDraw.Draw(img)
    k = width / 240
    for cx, cy in ((78, 62), (162, 62)):
        d.ellipse([(cx - 32) * k, (cy - 28) * k, (cx + 32) * k, (cy + 28) * k], fill=(236, 228, 214))
        px, py = cx, cy - 8
        d.ellipse([(px - 11) * k, (py - 13) * k, (px + 11) * k, (py + 13) * k], fill=(28, 18, 14))
        d.ellipse([(px - 5) * k, (py - 7) * k, (px - 1) * k, (py - 3) * k], fill=(255, 250, 240))
    return np.asarray(img).astype(np.float64) / 255


def draw_face(img, ids, zbuf, sid, turn, right, up, cam, s, ox, oy, H):
    face = face_image()
    fh, fw, _ = face.shape
    yy, xx = np.nonzero(ids == sid)
    if len(yy) == 0:
        return
    xw = (xx + 0.5 - ox) / s
    yw = (H - (yy + 0.5) - oy) / s
    p = np.outer(xw, right) + np.outer(yw, up) + np.outer(zbuf[yy, xx], cam)
    p = p @ rot_z(turn)
    y, z = p[:, 1] - B.PIVOT_Y, p[:, 2] - B.SEAT_Z
    v = y * math.cos(B.L) - z * math.sin(B.L)
    w = y * math.sin(B.L) + z * math.cos(B.L)
    v_front = B.GAP - B.SCREEN_T
    front = abs(v - v_front) < 0.6
    aw, ah = 154.2, 85.9
    uu = (p[:, 0] + aw / 2) / aw
    vv = 1 - (w - (B.SCREEN_H / 2 - ah / 2)) / ah
    lit = front & (uu >= 0) & (uu < 1) & (vv >= 0) & (vv < 1)
    img[yy[lit], xx[lit]] = face[(vv[lit] * fh).astype(int), (uu[lit] * fw).astype(int)]


def sensor_board():
    vc = (-B.WALL + 21.0) / 2 + 0.5
    w1 = B.POST_TOP + B.BAR_T
    local = B.box(-B.SENSOR_BOARD[0] / 2, B.SENSOR_BOARD[0] / 2, vc - B.SENSOR_BOARD[1] / 2,
                  vc + B.SENSOR_BOARD[1] / 2, w1 - 3.0, w1 - 1.4)
    return B.lean(local)


CABLE = (0.18, 0.18, 0.2)
ROLLER = (0.85, 0.85, 0.80)


def all_views(parts, folder):
    folder.mkdir(exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    base, head, coupler, bar = parts["base"], parts["head"], parts["coupler"], parts["top_bar"]
    cage, rollers = parts["roller_cage"], parts["rollers"]
    screen = B.screen_model(back=True)
    pins = B.union(B.lock_pins())
    spins = B.union(B.servo_pins())
    moving = [(head, PLA2), (screen, SCREEN), (bar, PLA2), (sensor_board(), SENSOR), (coupler, WHITE), (pins, SERVO)]
    paths = []

    def assembled(turn, with_cables=False):
        items = [(base, PLA), (cage.rotate((0, 0, turn / 2)), WHITE), (rollers.rotate((0, 0, turn / 2)), ROLLER),
                 (spins, SERVO)]
        items += [(m.rotate((0, 0, turn)), c) for m, c in moving]
        if with_cables:
            items += [(c, CABLE) for c in B.cables()]
        return items

    paths.append(render(assembled(0), folder / "1_mimo.png", -30, 14,
                        "MIMO: the screen is the face, the base turns the head", face=(5, 0)))
    paths.append(render(assembled(35), folder / "2_head_turned.png", -30, 14,
                        "The servo in the base turns the head (here 35 degrees)", face=(5, 35)))
    paths.append(render(assembled(0, True), folder / "3_cables_from_behind.png", 150, 22,
                        "Cables: down the back, through the hook, through the notch, to the Pi"))

    lift = {"cage": 12, "coupler": 30, "head": 70, "screen": 175, "bar": 215}
    exploded = [(base, PLA), (B.servo_model(), SERVO), (B.horn_model(kind="disc"), WHITE), (spins.translate((-40, 0, 0)), SERVO),
                (cage.translate((0, 0, lift["cage"])), WHITE), (rollers.translate((0, 0, lift["cage"])), ROLLER),
                (coupler.translate((0, 0, lift["coupler"])), WHITE),
                (head.translate((0, 0, lift["head"])), PLA2),
                (pins.translate((0, 45, lift["head"])), SERVO),
                (screen.translate((0, 0, lift["screen"])), SCREEN),
                (bar.translate((0, 0, lift["bar"])), PLA2),
                (sensor_board().translate((0, 0, lift["bar"])), SENSOR)]
    paths.append(render(exploded, folder / "4_how_it_goes_together.png", -35, 18,
                        "Bottom to top: base + servo, rollers, coupler, head + lock pins, screen, top bar"))

    half = B.box(-300, 0, -300, 300, -300, 400)
    cut = [(base ^ half, PLA), (B.servo_model() ^ half, SERVO), (B.horn_model(kind="disc") ^ half, WHITE), (spins ^ half, SENSOR),
           (cage ^ half, WHITE), (rollers ^ half, ROLLER),
           (coupler ^ half, WHITE), (head ^ half, PLA2), (screen ^ half, SCREEN), (pins ^ half, SERVO),
           (bar ^ half, PLA2), (sensor_board() ^ half, SENSOR)]
    paths.append(render([(m, c) for m, c in cut if not m.is_empty()], folder / "5_cut_in_half.png", 90, 5,
                        "Cut in half: the head rolls on the rollers, the servo only turns it"))

    paths.append(render([(head, PLA2)], folder / "6_head.png", 160, 40,
                        "Head: the screen leans on 2 posts; the top bar goes on the pegs"))
    paths.append(render([(base, PLA), (cage, WHITE), (rollers, ROLLER), (coupler, WHITE)],
                        folder / "7_rollers.png", -30, 50,
                        "Base with the roller ring and rollers in their groove, coupler in the middle"))
    paths.append(render([(base.rotate((180, 0, 0)), PLA), (B.servo_model().rotate((180, 0, 0)), SERVO),
                         (spins.rotate((180, 0, 0)), SENSOR)], folder / "8_base_underside.png", -30, 40,
                        "Base from below: servo in its pocket, held by 2 printed pins (purple) under its tabs"))
    paths.append(render([(B.top_bar_local().rotate((180, 0, 0)), PLA2)], folder / "9_top_bar.png", -30, 40,
                        "Top bar upside down (as it prints): sensor pocket, sockets for the post pegs"))
    pegs = B.union([B.horn_peg_local().rotate((180, 0, 0)).translate((s * 6.75, 0, B.HORN_TOP + B.COUPLER_T + 1.6))
                    for s in (-1, 1)])
    paths.append(render([(coupler, WHITE), (B.horn_model(0, kind="disc"), SERVO), (pegs, SENSOR)],
                        folder / "10_coupler.png", -30, 35,
                        "Coupler on the round metal horn: 2 printed pegs (purple), 2 pins turn the head"))
    lock_cut = B.box(-300, 300, -300, 0, -300, 400)
    paths.append(render([(base ^ lock_cut, PLA), (head ^ lock_cut, PLA2), (pins ^ lock_cut, SERVO),
                         (coupler ^ lock_cut, WHITE), (rollers ^ lock_cut, ROLLER), (cage ^ lock_cut, WHITE)],
                        folder / "11_lock_pins.png", 180, 8,
                        "Cut front to back: lock pins (blue) under the collar's ledge, rollers under the head"))

    printed = B.print_orientations(parts)
    layout, x = [], 0.0
    for name in ("base", "head", "top_bar", "coupler", "roller_cage", "small_parts"):
        m = printed[name]
        x0, y0, z0, x1, y1, z1 = m.bounding_box()
        layout.append((m.translate((x - x0, 0, 0)), PLA if name == "base" else PLA2))
        x += (x1 - x0) + 25
    paths.append(render(layout, folder / "12_print_layout.png", -25, 30,
                        "The 6 files the way they sit on the printer (no supports)"))
    for p in paths:
        print(f"  wrote {p.relative_to(folder.parent)}")
    return paths
