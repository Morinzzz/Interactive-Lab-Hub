"""Designs MIMO's 3D printed body and saves the print files. Run: python mimo_body.py"""

import math
import sys
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold, OpType

HERE = Path(__file__).resolve().parent
# smoothness of round parts
SEG = 96

# part sizes from store listings, and the range each fit must work for
SCREEN_W, SCREEN_H, SCREEN_T = 165.1, 103.9, 10.0
SCREEN_W_RANGE = (162.0, 170.5)
SCREEN_T_RANGE = (8.5, 12.0)
SCREEN_H_RANGE = (101.5, 106.0)

# the kit servo
SERVO_L_MAX, SERVO_W_MAX = 23.1, 13.0
SERVO_TABS_MAX = 33.0
SERVO_HOLES = (27.4, 28.4)
SERVO_SHAFT = 5.6
SERVO_TAB_T = 2.5
SERVO_TAB_TO_HORN = 12.0
SERVO_TAB_TO_HORN_SPREAD = 2.0
SHAFT_OFF_MAX = 1.0
HORN_REACH_MAX = 19.0
HORN_HOLE_R = (5.5, 8.5)

# the printed servo horns: six hole sizes
HORN_HOLES = (5.00, 4.85, 4.70, 4.55, 4.40, 4.25)
SPLINE_OD_RANGE = (4.5, 5.0)
HOLE_SHRINK_RANGE = (0.0, 0.3)
BITE_RANGE = (0.075, 0.25)
SPLINE_TOP_RANGE = (10.0, 13.5)
SPLINE_OUT_MIN = 3.0
PH_FLOOR = 1.2
PH_SOCKET = 2.4
PH_LEAD = 0.3
PH_ARM = (21.0, 7.5, 2.2)
PH_HUB_R = 4.2
PH_SCREW_R = 1.2
PH_NOTCH_X = (9.4, 7.4, 5.4, -5.4, -7.4, -9.4)

# the light sensor board
SENSOR_BOARD = (25.4, 17.8)

# walls and small edge details
WALL = 2.4
FOOT = 0.6
LEAD = 2.0

# the base and the collar the head turns on
BASE_W, BASE_D, BASE_H, BASE_R = 160.0, 130.0, 35.0, 20.0
COLLAR_IN, COLLAR_OUT, COLLAR_H = 20.0, 23.0, 7.0
FLANGE_R, FLANGE_Z = 25.5, 5.0
WELL_FLOOR = -8.0

# the rollers the head rolls on
ROLLER_D, ROLLER_L, N_ROLLERS = 6.0, 5.0, 10
ROLLER_R = 30.0
RACE_IN, RACE_OUT = 26.0, 34.0
RACE_FLOOR = -ROLLER_D
CAGE_IN, CAGE_OUT, CAGE_H = 26.4, 33.6, 3.0

# inside of the head, and the keys for the lock pins
CAVITY_R = FLANGE_R + 0.6
KEY_X = 25.4
KEY_W, KEY_T = 4.0, 3.2
KEY_Z0 = 1.0
KEY_FRONT = -14.0

# the screen holder: lean, lips, posts, and top bar
PED_W, PED_D, PED_H, PED_R = 176.0, 64.0, 38.0, 10.0
LEAN = 8.0
GAP = SCREEN_T_RANGE[1] + 0.5
LIP_FRONT = 6.0
END_GAP = 3.0
END_H = 10.0
POST_U = (56.0, 68.0)
POST_T = 6.0
BAR_GAP = SCREEN_H_RANGE[1] - SCREEN_H + 0.5
POST_TOP = SCREEN_H + BAR_GAP
PEG = (8.0, 4.0, 6.0)
BAR_T = 5.0
BAR_LIP = 7.5

# the coupler, pins, and slots that let the servo turn the head
COUPLER_T = 4.5
GROOVE_D = 2.0
PIN_R, PIN_Y = 4.0, 11.0
PIN_H = 25.0
PIN_SLOT = (2.0, 24.0)
PIN_CLEAR = 0.3
PEG_R, PEG_SLOT_R = 1.2, 1.3
CENTER_HOLE_R = 3.5
SERVO_PIN_Y = 13.9
SLOT_TOP = 33.5
SLOT_RIDGE = 0.0
LOCK_GAP = 0.5
BRIDGE_OK = 4.0
CONE_Z = COLLAR_H + 1.0
CONE_TOP = CONE_Z + (CAVITY_R - 15.0)

# how far the head turns each way in the checks (degrees)
TURN = 40.0

# heights and positions worked out from the sizes above
BASE_TOP = -2.0
BASE_BOT = BASE_TOP - BASE_H
HORN_TOP = 0.0
TAB_TOP = HORN_TOP - SERVO_TAB_TO_HORN
BODY_Y = SERVO_SHAFT
L = math.radians(LEAN)
CH_HALF = SCREEN_W / 2 + END_GAP
SEAT_Z = PED_H + (GAP + POST_T) * math.sin(L) + 0.1
PIVOT_Y = -((SCREEN_T / 2) * math.cos(L) + (SCREEN_H / 2) * math.sin(L))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl(x, y, r, z0, z1, r_top=None, segs=SEG):
    return Manifold.cylinder(z1 - z0, r, r if r_top is None else r_top, segs).translate((x, y, z0))


def union(parts):
    return Manifold.batch_boolean(list(parts), OpType.Add)


def rounded_rect(w, d, r):
    return CrossSection.batch_hull([CrossSection.circle(r, SEG).translate((sx * (w / 2 - r), sy * (d / 2 - r)))
                                    for sx in (-1, 1) for sy in (-1, 1)])


def slab(w, d, r, z0, z1, foot=0.0, top=0.0):
    parts = [rounded_rect(w, d, r).extrude(z1 - z0 - foot - top).translate((0, 0, z0 + foot))]
    if foot:
        parts.append(rounded_rect(w - 2 * foot, d - 2 * foot, r - foot).extrude(0.01).translate((0, 0, z0)))
    if top:
        parts.append(rounded_rect(w - 2 * top, d - 2 * top, r - top).extrude(0.01).translate((0, 0, z1 - 0.01)))
    return Manifold.batch_hull(parts)


def wedge_top(x0, x1, y0, y1, z0, z1, cut_side, lead=LEAD):
    if cut_side == "-y":
        top = box(x0, x1, y0 + lead, y1, z1 - 0.01, z1)
    else:
        top = box(x0, x1, y0, y1 - lead, z1 - 0.01, z1)
    return Manifold.batch_hull([box(x0, x1, y0, y1, z0, z1 - lead), top])


def roofed_box(x0, x1, y0, y1, z0, z1, ridge="x", flat=0.0):
    if ridge == "x":
        rise = (y1 - y0 - flat) / 2
        top = box(x0, x1, y0 + rise, y1 - rise, z1 + rise - 0.01, z1 + rise)
    else:
        rise = (x1 - x0 - flat) / 2
        top = box(x0 + rise, x1 - rise, y0, y1, z1 + rise - 0.01, z1 + rise)
    return Manifold.batch_hull([box(x0, x1, y0, y1, z0, z1), top])


def chamfered_box(x0, x1, y0, y1, z0, z1, c):
    return Manifold.batch_hull([box(x0, x1, y0, y1, z0, z1 - c), box(x0 + c, x1 - c, y0 + c, y1 - c, z1 - 0.01, z1)])


def lean(m):
    return m.rotate((-LEAN, 0, 0)).translate((0, PIVOT_Y, SEAT_Z))


def lean_point(u, v, w):
    y = v * math.cos(L) + w * math.sin(L)
    z = -v * math.sin(L) + w * math.cos(L)
    return (u, y + PIVOT_Y, z + SEAT_Z)


def base():
    part = slab(BASE_W, BASE_D, BASE_R, BASE_BOT, BASE_TOP, foot=FOOT, top=1.5)
    part = part + cyl(0, 0, COLLAR_OUT, BASE_TOP - 0.5, COLLAR_H)
    part = part + Manifold.batch_hull([cyl(0, 0, COLLAR_OUT, FLANGE_Z - (FLANGE_R - COLLAR_OUT), FLANGE_Z),
                                       cyl(0, 0, FLANGE_R, FLANGE_Z, COLLAR_H - 0.8),
                                       cyl(0, 0, FLANGE_R - 0.8, COLLAR_H - 0.01, COLLAR_H)])

    w2 = SERVO_W_MAX / 2 + 0.3
    y_front = BODY_Y - SERVO_L_MAX / 2 - 0.3
    tab_bot = TAB_TOP - SERVO_TAB_T
    cuts = [
        cyl(0, 0, RACE_OUT, RACE_FLOOR, BASE_TOP + 1) - cyl(0, 0, RACE_IN, RACE_FLOOR - 1, BASE_TOP + 2),
        cyl(0, 0, COLLAR_IN, WELL_FLOOR, COLLAR_H + 1),
        box(-w2, w2, y_front, BODY_Y + SERVO_L_MAX / 2 + 0.3, TAB_TOP - 0.5, WELL_FLOOR + 0.5),
        Manifold.batch_hull([
            box(-w2, w2, BODY_Y - SERVO_TABS_MAX / 2 - 0.3, BODY_Y + SERVO_TABS_MAX / 2 + 0.3, BASE_BOT + 1, TAB_TOP),
            box(-w2 - 1, w2 + 1, BODY_Y - SERVO_TABS_MAX / 2 - 1.3, BODY_Y + SERVO_TABS_MAX / 2 + 1.3,
                BASE_BOT - 1, BASE_BOT + 0.01)]),
        box(-w2 - 2, w2 + 2, BODY_Y - SERVO_TABS_MAX / 2 - 3.3, BODY_Y + SERVO_TABS_MAX / 2 + 3.3,
            BASE_BOT - 1, tab_bot - 0.5),
        roofed_box(-5, 18, y_front - 9, y_front + 1, BASE_BOT - 1, BASE_BOT + 7, "x"),
        roofed_box(10, 18, y_front - 9, BASE_D / 2 + 1, BASE_BOT - 1, BASE_BOT + 7, "y"),
        box(-13, 13, BASE_D / 2 - 10, BASE_D / 2 + 1, BASE_TOP - 16, BASE_TOP + 1),
    ]
    for s in (-1, 1):
        y = BODY_Y + s * SERVO_PIN_Y
        cuts.append(roofed_box(-BASE_W / 2 - 1, 12.0, y - KEY_W / 2 - 0.3, y + KEY_W / 2 + 0.3,
                               tab_bot - 0.3 - KEY_T - 0.3, tab_bot - 0.3 + 0.3, "x"))
    for s in (-1, 1):
        ya, yb = sorted((BODY_Y + s * (SERVO_L_MAX / 2 + 0.3), BODY_Y + s * (SERVO_TABS_MAX / 2 + 0.3)))
        cuts.append(roofed_box(-w2, w2, ya, yb, TAB_TOP - 1.0, TAB_TOP, "x"))
    for s in (-1, 1):
        ya, yb = BODY_Y + s * SERVO_HOLES[0] / 2, BODY_Y + s * SERVO_HOLES[1] / 2
        cuts.append(Manifold.batch_hull([cyl(0, ya, 0.85, TAB_TOP - 1, TAB_TOP + 8, segs=24),
                                         cyl(0, yb, 0.85, TAB_TOP - 1, TAB_TOP + 8, segs=24)]))
    return part - union(cuts)


def roller_cage():
    ring = cyl(0, 0, CAGE_OUT, RACE_FLOOR, RACE_FLOOR + CAGE_H) - cyl(0, 0, CAGE_IN, RACE_FLOOR - 1, RACE_FLOOR + CAGE_H + 1)
    pockets = [box(ROLLER_R - ROLLER_L / 2 - 0.3, ROLLER_R + ROLLER_L / 2 + 0.3, -ROLLER_D / 2 - 0.3,
                   ROLLER_D / 2 + 0.3, RACE_FLOOR - 1, RACE_FLOOR + CAGE_H + 1).rotate((0, 0, i * 360 / N_ROLLERS))
               for i in range(N_ROLLERS)]
    return ring - union(pockets)


def roller_local():
    c = 0.4
    return Manifold.batch_hull([cyl(0, 0, ROLLER_D / 2 - c, 0, 0.01, segs=48), cyl(0, 0, ROLLER_D / 2, c, ROLLER_L - c, segs=48),
                                cyl(0, 0, ROLLER_D / 2 - c, ROLLER_L - 0.01, ROLLER_L, segs=48)])


def rollers(turn=0.0):
    one = roller_local().translate((0, 0, -ROLLER_L / 2)).rotate((0, 90, 0))
    one = one.translate((ROLLER_R, 0, RACE_FLOOR + ROLLER_D / 2))
    return union([one.rotate((0, 0, i * 360 / N_ROLLERS + turn)) for i in range(N_ROLLERS)])


def coupler(horn_top=HORN_TOP, dx=0.0, dy=0.0, arm=False):
    z0 = horn_top - (GROOVE_D if arm else 0.0)
    z1 = z0 + COUPLER_T
    plate = union([box(-11, 11, -6.5, 6.5, z0, z1), box(-6, 6, -PIN_Y - 5, PIN_Y + 5, z0, z1)])
    pins = union([Manifold.batch_hull([cyl(0, s * PIN_Y, PIN_R, z1 - 0.01, z1 + PIN_H - 1),
                                       cyl(0, s * PIN_Y, PIN_R - 1, z1 + PIN_H - 0.01, z1 + PIN_H)]) for s in (-1, 1)])
    cuts = [box(-20, 20, -4.0, 4.0, z0 - 1, z0 + GROOVE_D),
            cyl(0, 0, CENTER_HOLE_R, z0 - 1, z1 + 1)]
    for s in (-1, 1):
        cuts.append(Manifold.batch_hull([cyl(s * HORN_HOLE_R[0], 0, PEG_SLOT_R, z0 - 1, z1 + 1, segs=32),
                                         cyl(s * HORN_HOLE_R[1], 0, PEG_SLOT_R, z0 - 1, z1 + 1, segs=32)]))
    return (plate + pins - union(cuts)).translate((dx, dy, 0))


def horn_peg_local():
    head = cyl(0, 0, 2.6, 0, 1.6, segs=32)
    straight = 1.6 + COUPLER_T
    shank = cyl(0, 0, PEG_R, 1.59, straight, segs=32)
    tip = cyl(0, 0, PEG_R, straight - 0.01, straight + 3.0, r_top=1.0, segs=32)
    return head + shank + tip


def printed_horn_local(hole_d, notches=0):
    L2, W2, T = PH_ARM[0] / 2, PH_ARM[1] / 2, PH_ARM[2]
    c = 0.5
    arm = Manifold.batch_hull([box(-L2, L2, -W2, W2, -T, -c), box(-L2 + c, L2 - c, -W2 + c, W2 - c, -0.01, 0)])
    z_bot = -(PH_FLOOR + PH_SOCKET)
    hub = cyl(0, 0, PH_HUB_R, z_bot, -T + 0.05)
    r = hole_d / 2
    cuts = [cyl(0, 0, r, z_bot - 1, -PH_FLOOR, segs=128),
            cyl(0, 0, r + PH_LEAD, z_bot - 0.01, z_bot + PH_LEAD, r_top=r, segs=128),
            cyl(0, 0, PH_SCREW_R, -PH_FLOOR - 0.5, 1, segs=48),
            cyl(0, 0, PH_SCREW_R + 0.3, -0.3, 0.01, r_top=PH_SCREW_R + 0.31, segs=48)]
    for x in PH_NOTCH_X[:notches]:
        cuts.append(cyl(x, W2, 0.55, z_bot - 1, 1, segs=24))
    return arm + hub - union(cuts)


def printed_horn(hole_d=HORN_HOLES[2], top=HORN_TOP, angle=0.0, dx=0.0, dy=0.0):
    return printed_horn_local(hole_d).rotate((0, 0, angle)).translate((dx, dy, top))


def horn_set():
    items = []
    for row in range(2):
        for i, d in enumerate(HORN_HOLES):
            h = printed_horn_local(d, i + 1).rotate((180, 0, 0)).rotate((0, 0, 90))
            items.append(h.translate((i * 12.0, row * 26.0, 0)))
    return on_bed(union(items))


def servo_top(spline_top, out=SPLINE_OUT_MIN):
    return cyl(0, 0, 5.9, spline_top - out - 6, spline_top - out)


def holder():
    outer = CH_HALF + WALL
    parts = [
        box(-outer, outer, -WALL, GAP + POST_T, -8, 0),
        wedge_top(-outer, outer, -WALL, 0, -1, LIP_FRONT, "+y"),
    ]
    for s in (-1, 1):
        a, b = sorted((s * CH_HALF, s * outer))
        ta, tb = (a + LEAD, b) if s > 0 else (a, b - LEAD)
        parts.append(Manifold.batch_hull([box(a, b, -WALL, GAP + POST_T, -1, END_H - LEAD),
                                          box(ta, tb, -WALL, GAP + POST_T, END_H - 0.01, END_H)]))
        a, b = sorted((s * POST_U[0], s * POST_U[1]))
        parts.append(box(a, b, GAP, GAP + POST_T, -1, POST_TOP))
        pc = s * (POST_U[0] + POST_U[1]) / 2
        parts.append(chamfered_box(pc - PEG[0] / 2, pc + PEG[0] / 2, GAP + 0.5, GAP + 0.5 + PEG[1],
                                   POST_TOP - 0.01, POST_TOP + PEG[2], 1.0))
    return union(parts)


def cable_hook():
    y0, y1, z0, z1 = 24.0, 30.0, PED_H - 0.5, PED_H + 22.0
    parts = []
    for s in (-1, 1):
        a, b = sorted((s * 9.0, s * 14.0))
        parts.append(box(a, b, y0, y1, z0, z1))
        c, d = sorted((s * 4.0, s * 9.0))
        parts.append(Manifold.batch_hull([box(a, b, y0, y1, z1 - 7, z1),
                                          box(c, d, y0, y1, z1 - 1.5, z1)]))
    return union(parts)


def head():
    part = slab(PED_W, PED_D, PED_R, 0, PED_H, foot=FOOT, top=1.0)
    part = part + lean(holder()) + cable_hook()
    sx = PIN_R + PIN_CLEAR
    cuts = [
        cyl(0, 0, CAVITY_R, -1, CONE_Z),
        cyl(0, 0, CAVITY_R + 1.0, -0.01, 1.0, r_top=CAVITY_R),
        cyl(0, 0, CAVITY_R, CONE_Z - 0.01, CONE_TOP, r_top=15.0),
    ]
    for s in (-1, 1):
        a, b = sorted((s * PIN_SLOT[0], s * PIN_SLOT[1]))
        cuts.append(roofed_box(-sx, sx, a, b, -1, SLOT_TOP, "y", flat=SLOT_RIDGE))
        cuts.append(Manifold.batch_hull([box(-sx - 1, sx + 1, a - 1, b + 1, CONE_TOP - 0.01, CONE_TOP),
                                         box(-sx, sx, a, b, CONE_TOP + 1, CONE_TOP + 1.01)]))
    for s in (-1, 1):
        tunnel = roofed_box(KEY_X - KEY_W / 2 - 0.3, KEY_X + KEY_W / 2 + 0.3, KEY_FRONT, PED_D / 2 + 1,
                            KEY_Z0, KEY_Z0 + KEY_T + 0.6, "y")
        line = FLANGE_Z - FLANGE_R - LOCK_GAP + 0.6
        x_in, x_out = KEY_X - KEY_W / 2 - 1.5, KEY_X + KEY_W / 2 + 1.5
        above = Manifold.batch_hull([box(x_in, x_in + 0.01, KEY_FRONT - 1, PED_D / 2 + 2, x_in + line, 30),
                                     box(x_in, x_out, KEY_FRONT - 1, PED_D / 2 + 2, 29.99, 30),
                                     box(x_out - 0.01, x_out, KEY_FRONT - 1, PED_D / 2 + 2, x_out + line, 30)])
        tunnel = tunnel - above
        cuts.append(tunnel if s > 0 else tunnel.mirror((1, 0, 0)))
    return part - union(cuts)


def lock_pins(bump=True):
    parts = []
    for s in (-1, 1):
        x = s * KEY_X
        bar = box(x - KEY_W / 2, x + KEY_W / 2, KEY_FRONT + 0.5, PED_D / 2, KEY_Z0, KEY_Z0 + KEY_T)
        line = FLANGE_Z - FLANGE_R - LOCK_GAP
        x_in, x_out = KEY_X - KEY_W / 2 - 1.0, KEY_X + KEY_W / 2 + 1.0
        bevel = Manifold.batch_hull([box(x_in, x_in + 0.01, KEY_FRONT, PED_D / 2 - 0.01, x_in + line, 20),
                                     box(x_in, x_out, KEY_FRONT, PED_D / 2 - 0.01, 19.99, 20),
                                     box(x_out - 0.01, x_out, KEY_FRONT, PED_D / 2 - 0.01, x_out + line, 20)])
        if s < 0:
            bevel = bevel.mirror((1, 0, 0))
        bar = bar - bevel
        grip = box(x - 5, x + 5, PED_D / 2, PED_D / 2 + 4, KEY_Z0, KEY_Z0 + KEY_T)
        xb = x + s * KEY_W / 2
        bump_m = box(min(xb, xb + s * 0.5), max(xb, xb + s * 0.5), PED_D / 2 - 5, PED_D / 2 - 3, KEY_Z0, KEY_Z0 + KEY_T)
        parts.append(bar + grip + (bump_m if bump else box(0, 0.01, 0, 0.01, 0, 0.01).translate((x, PED_D / 2, KEY_Z0))))
    return parts


def servo_pins(bump=True):
    tab_bot = TAB_TOP - SERVO_TAB_T
    parts = []
    for s in (-1, 1):
        y = BODY_Y + s * SERVO_PIN_Y
        z0, z1 = tab_bot - 0.3 - KEY_T, tab_bot - 0.3
        bar = box(-BASE_W / 2, 11.5, y - KEY_W / 2, y + KEY_W / 2, z0, z1)
        grip = box(-BASE_W / 2 - 4, -BASE_W / 2, y - 5, y + 5, z0, z1)
        bump_m = box(-BASE_W / 2 + 3, -BASE_W / 2 + 5, y + KEY_W / 2, y + KEY_W / 2 + 0.5, z0, z1)
        parts.append(bar + grip + bump_m if bump else bar + grip)
    return parts


def top_bar_local():
    w0, w1 = POST_TOP, POST_TOP + BAR_T
    u_end = POST_U[1] + 2.0
    bar = box(-u_end, u_end, -WALL, GAP + POST_T, w0, w1)
    platform = box(-17.0, 17.0, -WALL, 21.0, w0, w1)
    lip = Manifold.batch_hull([box(-u_end, u_end, -WALL, -0.3, w0 - BAR_LIP + LEAD, w0 + 0.01),
                               box(-u_end, u_end, -WALL, -0.3 - LEAD, w0 - BAR_LIP, w0 - BAR_LIP + 0.01)])
    part = bar + platform + lip
    vc = (-WALL + 21.0) / 2 + 0.5
    bx, by = SENSOR_BOARD[0] / 2 + 0.5, SENSOR_BOARD[1] / 2 + 0.5
    cuts = []
    for s in (-1, 1):
        pc = s * (POST_U[0] + POST_U[1]) / 2
        cuts.append(box(pc - PEG[0] / 2 - 0.4, pc + PEG[0] / 2 + 0.4, GAP + 0.1, GAP + 0.9 + PEG[1],
                        w0 - 1, w0 + PEG[2] + 0.8))
    seat = 1.2
    pocket = Manifold.batch_hull([box(-bx, bx, vc - by, vc + by, w1 - 3.0, w1 + 1),
                                  box(-bx + seat, bx - seat, vc - by + seat, vc + by - seat,
                                      w1 - 3.0 - seat, w1 - 3.0 - seat + 0.01)])
    window = box(-bx + seat, bx - seat, vc - by + seat, vc + by - seat, w0 - 1, w1)
    ribs = union([cyl(s * 7.0, vc + t * by, 0.6, w1 - 3.1, w1 + 1, segs=24) for s in (-1, 1) for t in (-1, 1)])
    cuts.append(pocket - ribs + window)
    cuts.append(Manifold.batch_hull([box(-bx - 0.4, bx + 0.4, vc - by - 0.4, vc + by + 0.4, w1 - 0.01, w1 + 0.01),
                                     box(-bx, bx, vc - by, vc + by, w1 - 0.43, w1 - 0.42)]))
    for s in (-1, 1):
        a, b = sorted((s * 10.0, s * 22.0))
        cuts.append(box(a, b, vc - 5, vc + 5, w0 - 1, w1 + 1))
    return part - union(cuts)


def top_bar():
    return lean(top_bar_local())


def screen_model(w=SCREEN_W, t=SCREEN_T, h=SCREEN_H, lift=0.0, back=False):
    v0 = (GAP - t - 0.02) if back else 0.02
    return lean(box(-w / 2, w / 2, v0, v0 + t, 0.05 + lift, h + lift))


def servo_model(tab_to_horn=SERVO_TAB_TO_HORN):
    by, tab_bot = BODY_Y, TAB_TOP - SERVO_TAB_T
    top = TAB_TOP + 4.5
    body = box(-12.2 / 2, 12.2 / 2, by - 22.9 / 2, by + 22.9 / 2, tab_bot - 16.0, top)
    tabs = box(-12.2 / 2, 12.2 / 2, by - 32.5 / 2, by + 32.5 / 2, tab_bot, TAB_TOP)
    boss = cyl(0, 0, 5.8, top - 0.1, TAB_TOP + tab_to_horn - 2.0)
    return body + tabs + boss


def horn_model(angle=0.0, horn_top=HORN_TOP, kind="arm"):
    if kind == "disc":
        part = cyl(0, 0, 10.0, horn_top - 2.0, horn_top)
    else:
        part = cyl(0, 0, 3.6, horn_top - 3.0, horn_top) + box(-HORN_REACH_MAX, HORN_REACH_MAX, -3.0, 3.0,
                                                              horn_top - 1.6, horn_top)
    return part.rotate((0, 0, angle))


def cable(points, r):
    pts = [np.array(p, float) for p in points]
    return union([Manifold.batch_hull([Manifold.sphere(r, 16).translate(tuple(a)),
                                       Manifold.sphere(r, 16).translate(tuple(b))])
                  for a, b in zip(pts, pts[1:])])


def cables():
    hook = (0, 27, PED_H + 14)
    notch = (0, BASE_D / 2 - 5, BASE_TOP - 14)
    out = (0, BASE_D / 2 + 60, BASE_BOT + 3)
    qwiic = cable([lean_point(-17, 15, POST_TOP + BAR_T - 2), lean_point(-12, GAP + POST_T + 3, POST_TOP - 10),
                   lean_point(-8, GAP + POST_T + 3, SCREEN_H * 0.3),
                   hook, (0, 42, PED_H + 4), notch, (0, BASE_D / 2 + 20, BASE_TOP - 14), out], 1.6)
    side = [lean_point(SCREEN_W / 2 + 18, SCREEN_T / 2, SCREEN_H * 0.5),
            lean_point(SCREEN_W / 2 + 30, SCREEN_T + 20, SCREEN_H * 0.4),
            (40, 32, PED_H + 16), hook, (0, 42, PED_H + 4), notch, (0, BASE_D / 2 + 20, BASE_TOP - 14), out]
    hdmi = cable(side, 3.2)
    y_front = BODY_Y - SERVO_L_MAX / 2
    servo = cable([(0, y_front - 2, BASE_BOT + 3), (14, y_front - 5, BASE_BOT + 3),
                   (14, BASE_D / 2 + 5, BASE_BOT + 3), (14, BASE_D / 2 + 30, BASE_BOT + 3)], 1.4)
    return [qwiic, hdmi, servo]


def save_stl(m, path):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float32)
    t = np.asarray(mesh.tri_verts).astype(np.int64)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
    rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
    with open(path, "wb") as f:
        f.write(b"MIMO".ljust(80, b" "))
        f.write(np.uint32(len(t)).tobytes())
        f.write(rec.tobytes())


def save_3mf(m, path, name):
    import zipfile
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    tri = np.asarray(mesh.tri_verts).astype(np.int64)
    v = v - np.array([v[:, 0].min() - 10.0, v[:, 1].min() - 10.0, v[:, 2].min()])
    verts = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in v)
    tris = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tri)
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">MIMO {name}</metadata>'
             f'<resources><object id="1" type="model" name="{name}"><mesh>'
             f'<vertices>{verts}</vertices><triangles>{tris}</triangles>'
             '</mesh></object></resources><build><item objectid="1"/></build></model>')
    types = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
             '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def on_bed(m):
    x0, y0, z0, x1, y1, z1 = m.bounding_box()
    return m.translate((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0))


def small_parts():
    items = []
    for i in range(12):
        items.append(roller_local().translate(((i % 6) * 9.0, (i // 6) * 9.0, 0)))
    for k, pin in enumerate(lock_pins()):
        flat = on_bed(pin)
        items.append(flat.translate((60 + k * 14, 10, 0)))
    for i in range(4):
        items.append(horn_peg_local().translate((i * 8.0, -10.0, 0)))
    for k, pin in enumerate(servo_pins()):
        flat = on_bed(pin)
        x0, y0, _, x1, y1, _ = flat.bounding_box()
        items.append(flat.translate((-x0 - 5, -25 - k * 14 - y0, 0)))
    return on_bed(union(items))


def print_orientations(parts):
    return {
        "base": on_bed(parts["base"]),
        "head": on_bed(parts["head"].rotate((0, 0, 45))),
        "top_bar": on_bed(top_bar_local().rotate((180, 0, 0))),
        "coupler": on_bed(parts["coupler"]),
        "roller_cage": on_bed(roller_cage()),
        "small_parts": small_parts(),
        "horn_set": horn_set(),
    }


def over_air(m, limit_deg=45.0):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    tri = np.asarray(mesh.tri_verts).astype(np.int64)
    a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1) / 2
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    zc = (a[:, 2] + b[:, 2] + c[:, 2]) / 3
    idx = np.nonzero((n[:, 2] < -math.sin(math.radians(limit_deg)) - 1e-3) & (zc > v[:, 2].min() + 0.05))[0]
    parent = {int(i): int(i) for i in idx}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i in idx:
        for vv in tri[i]:
            if vv in seen:
                parent[find(int(i))] = find(seen[vv])
            else:
                seen[vv] = int(i)
    groups = {}
    for i in idx:
        groups.setdefault(find(int(i)), []).append(int(i))
    out = []
    for g in groups.values():
        g = np.array(g)
        pts = np.unique(np.round(np.vstack([a[g], b[g], c[g]])[:, :2], 6), axis=0)
        ctr = pts.mean(0)
        if len(pts) >= 3:
            _, _, axes = np.linalg.svd(pts - ctr, full_matrices=False)
            width = np.ptp((pts - ctr) @ axes[-1])
        else:
            width = 0.0
        out.append((float(area[g].sum()), float(width), float(zc[g].mean()), ctr))
    return out


def overhang_area(m, limit_deg=45.0):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    t = np.asarray(mesh.tri_verts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    cr = np.cross(b - a, c - a)
    area = np.linalg.norm(cr, axis=1) / 2
    nz = cr[:, 2] / np.maximum(np.linalg.norm(cr, axis=1), 1e-12)
    zmin = np.minimum(np.minimum(a[:, 2], b[:, 2]), c[:, 2])
    down = (nz < -math.sin(math.radians(90 - limit_deg))) & (zmin > 0.3)
    return float(area[down].sum())


def pin_follows(dx, dy, servo_deg):
    a = math.radians(servo_deg)
    px = dx + (-PIN_Y * math.sin(a))
    py = dy + (PIN_Y * math.cos(a))
    return math.degrees(math.atan2(-px, py)), math.hypot(px, py)


def check(parts):
    problems = []

    def apart(a_name, a, b_name, b):
        vol = (a ^ b).volume()
        ok = vol < 0.05
        if not ok:
            problems.append(f"{a_name} hits {b_name}")
        print(f"  {a_name:44} vs {b_name:18} {'ok' if ok else f'OVERLAP {vol:.2f} mm3'}")

    def need(label, ok, detail):
        if not ok:
            problems.append(label)
        print(f"  {label:63} {'ok' if ok else 'PROBLEM'}  ({detail})")

    ba, hd, bar = parts["base"], parts["head"], parts["top_bar"]
    cage, rl = parts["roller_cage"], parts["rollers"]

    print("Servo, horn and coupler (round metal horn, or plastic arm horn in the groove):")
    apart("servo", servo_model(), "base", ba)
    for d in (-SERVO_TAB_TO_HORN_SPREAD, 0.0, SERVO_TAB_TO_HORN_SPREAD):
        ht = HORN_TOP + d
        for kind in ("arm", "disc"):
            arm = kind == "arm"
            for ang in (-90, 0, 90):
                apart(f"{kind} horn {d:+.0f} mm, turned {ang:+d}", horn_model(ang, ht, kind), "base", ba)
                for off in ((0, 0), (SHAFT_OFF_MAX, 0), (-SHAFT_OFF_MAX, -SHAFT_OFF_MAX)):
                    apart(f"coupler on {kind} {d:+.0f} mm, off {off}, {ang:+d}",
                          coupler(ht, *off, arm=arm).rotate((0, 0, ang)), "base", ba)
            apart(f"coupler on {kind} {d:+.0f} mm", coupler(ht, arm=arm), "head", hd)
            apart(f"coupler on {kind} {d:+.0f} mm", coupler(ht, arm=arm), "rollers", rl)
            z0 = ht - (GROOVE_D if arm else 0)
            grip = (z0 + COUPLER_T + PIN_H - 1.0) - (CONE_TOP + 1.0)
            spare = SLOT_TOP + (PIN_R + PIN_CLEAR) - (PIN_R - 1.0) - (z0 + COUPLER_T + PIN_H)
            need(f"pin grips the head: {kind} horn, servo {d:+.0f} mm", grip >= 4.0 and spare >= 3.0,
                 f"{grip:.1f} mm of full-width grip, {spare:.1f} mm spare above")
    peg_len = horn_peg_local().bounding_box()[5] - 1.6
    need("horn pegs reach 3 mm into the metal horn", peg_len - COUPLER_T >= 3.0, f"{peg_len - COUPLER_T:.1f} mm")

    print("Two pins turn the head (no sideways push), and the coupler can be off center:")
    lo, hi = PIN_SLOT[0] + PIN_R + PIN_CLEAR, PIN_SLOT[1] - PIN_R - PIN_CLEAR
    along = [PIN_Y + d for d in (-SHAFT_OFF_MAX, SHAFT_OFF_MAX)]
    need("pins stay inside their slots when the shaft is off center", lo <= min(along) and max(along) <= hi,
         f"pins sit {min(along):.1f} to {max(along):.1f} mm out, slots allow {lo:.1f} to {hi:.1f}")
    hole_lo, hole_hi = 6.5 - SHAFT_OFF_MAX, 7.0 + SHAFT_OFF_MAX
    need("horn pegs can slide in the coupler slots to follow the head",
         HORN_HOLE_R[0] <= hole_lo and hole_hi <= HORN_HOLE_R[1],
         f"pegs need {hole_lo:.1f} to {hole_hi:.1f} mm, slots give {HORN_HOLE_R[0]} to {HORN_HOLE_R[1]}")
    play = math.degrees(PIN_CLEAR / PIN_Y + (PEG_SLOT_R - PEG_R) / 6.5)
    need("head wobble on the drive is small", play <= 5.0, f"about +-{play:.1f} degrees")
    web = HORN_HOLE_R[0] - PEG_SLOT_R - CENTER_HOLE_R
    need("coupler wall between the middle hole and the slots", web >= 0.7, f"{web:.2f} mm")
    end_wall = 11.0 - (HORN_HOLE_R[1] + PEG_SLOT_R)
    need("coupler wall at the ends of the slots", end_wall >= 1.0, f"{end_wall:.2f} mm")
    cage_wall = min(ROLLER_R - ROLLER_L / 2 - 0.3 - CAGE_IN, CAGE_OUT - (ROLLER_R + ROLLER_L / 2 + 0.3))
    need("roller ring walls", cage_wall >= 0.8, f"{cage_wall:.2f} mm")

    print("Servo held up by printed pins (no screws needed):")
    sp = union(servo_pins(bump=False))
    apart("servo pins", sp, "base", ba)
    apart("servo pins", sp, "servo", servo_model())
    dropped = (servo_model().translate((0, 0, -1.0)) ^ sp).volume()
    need("servo can't drop more than 1 mm", dropped > 1.0, f"{dropped:.1f} mm3 overlap when dropped 1 mm")

    print("Rollers (the head rolls instead of sliding):")
    apart("rollers", rl, "base", ba)
    apart("rollers", rl, "cage", cage)
    apart("cage", cage, "base", ba)
    for ang in (-TURN, 0, TURN):
        apart(f"head turned {ang:+.0f}", hd.rotate((0, 0, ang)), "base", ba)
        apart(f"head turned {ang:+.0f}", hd.rotate((0, 0, ang)), "rollers", rl.rotate((0, 0, ang / 2)))
        apart(f"head turned {ang:+.0f}", hd.rotate((0, 0, ang)), "cage", cage.rotate((0, 0, ang / 2)))
    touching = (hd.translate((0, 0, -0.2)) ^ rl).volume()
    need("head rests on the rollers", touching > 1.0, f"{touching:.1f} mm3 overlap when pushed down 0.2 mm")
    need("rollers stay under the head", ROLLER_R - ROLLER_L / 2 > CAVITY_R + 1.0, "inside ends clear the hole under the head")

    print("Lock pins (head can turn but not lift off):")
    pins = union(lock_pins(bump=False))
    apart("head lowered on from above (no pins)", hd.translate((0, 0, 0.3)) + hd.translate((0, 0, 40)), "base", ba)
    for ang in (-TURN, 0, TURN):
        apart(f"lock pins, head turned {ang:+.0f}", pins.rotate((0, 0, ang)), "base", ba)
        apart(f"lock pins, head turned {ang:+.0f}", pins.rotate((0, 0, ang)), "coupler", parts["coupler"])
        apart(f"lock pins, head turned {ang:+.0f}", pins.rotate((0, 0, ang)), "rollers", rl.rotate((0, 0, ang / 2)))
    apart("lock pins", pins, "head", hd)
    lifted = (pins.translate((0, 0, 1.5)) ^ ba).volume()
    need("head can't lift more than 1.5 mm (pins catch the ledge)", lifted > 1.0, f"{lifted:.1f} mm3 overlap when lifted")

    print("Head turning with the screen and top bar:")
    for ang in (-TURN, 0, TURN):
        apart(f"screen turned {ang:+.0f}", screen_model().rotate((0, 0, ang)), "base", ba)
        apart(f"top bar turned {ang:+.0f}", bar.rotate((0, 0, ang)), "base", ba)

    print("Screens of different sizes (top bar on):")
    for w in (SCREEN_W_RANGE[0], SCREEN_W, SCREEN_W_RANGE[1]):
        for t in (SCREEN_T_RANGE[0], SCREEN_T, SCREEN_T_RANGE[1]):
            for back in (False, True):
                where = "on the posts" if back else "at the front"
                apart(f"screen {w:.1f} x {t:.1f} {where}", screen_model(w, t, back=back), "head", hd)
                apart(f"screen {w:.1f} x {t:.1f} {where}", screen_model(w, t, back=back), "top bar", bar)
            apart(f"screen {w:.1f} x {t:.1f} going in from above", screen_model(w, t, lift=0.5) +
                  lean(box(-w / 2, w / 2, 0.02, t, 1.0, 400)), "head", hd)
    for h in (SCREEN_H_RANGE[0], SCREEN_H, SCREEN_H_RANGE[1]):
        apart(f"screen {h:.1f} tall", screen_model(h=h, back=True), "top bar", bar)
        overlap = h - (POST_TOP - BAR_LIP)
        need(f"top bar lip overlaps a {h:.1f} mm tall screen", overlap >= 2.0, f"{overlap:.1f} mm")
    apart("top bar", bar, "head", hd)
    seated = (bar.translate((0, 0, -0.3)) ^ hd).volume()
    need("top bar sits on the post tops", seated > 1.0, f"{seated:.1f} mm3 overlap when pushed down 0.3 mm")

    print("Printed horn (only if the servo's own horn is lost):")
    misses = []
    for od in np.linspace(SPLINE_OD_RANGE[0], SPLINE_OD_RANGE[1], 11):
        for shrink in np.linspace(HOLE_SHRINK_RANGE[0], HOLE_SHRINK_RANGE[1], 7):
            bites = [(od - (d - shrink)) / 2 for d in HORN_HOLES]
            if not any(BITE_RANGE[0] - 1e-9 <= b <= BITE_RANGE[1] + 1e-9 for b in bites):
                misses.append(f"{od:.2f}/{shrink:.2f}")
    need("one of the 6 holes is a press fit for every shaft size and printer", not misses,
         f"shafts {SPLINE_OD_RANGE[0]}-{SPLINE_OD_RANGE[1]} mm, holes printed 0-{HOLE_SHRINK_RANGE[1]} mm small"
         + (f"; misses {misses}" if misses else ""))
    step = max(a - b for a, b in zip(HORN_HOLES, HORN_HOLES[1:]))
    need("sizes step finer than the press-fit window", step <= 2 * (BITE_RANGE[1] - BITE_RANGE[0]) + 1e-9,
         f"{step:.2f} mm steps, window {2 * (BITE_RANGE[1] - BITE_RANGE[0]):.2f} mm")
    side, ring = PH_ARM[1] / 2 - max(HORN_HOLES) / 2, PH_HUB_R - max(HORN_HOLES) / 2
    need("plastic around the biggest hole", side >= 1.2 and ring >= 1.5, f"{side:.2f} mm at the arm sides, {ring:.2f} mm in the ring")
    need("horn stops on the shaft top before it can touch the servo", SPLINE_OUT_MIN - PH_SOCKET >= 0.3,
         f"{SPLINE_OUT_MIN - PH_SOCKET:.1f} mm gap when the shaft sticks out the least")
    engaged = PH_SOCKET - PH_LEAD
    grip_torque = 0.5 * 30.0 * math.pi * SPLINE_OD_RANGE[0] * engaged * SPLINE_OD_RANGE[0] / 2 / 1000
    need("teeth cut deep and long enough to turn the head", grip_torque >= 3 * 0.25,
         f"{engaged:.1f} mm gripped, about {grip_torque:.2f} N m before the plastic shears, servo makes at most 0.25 N m")
    picks, ran_out = [], 0
    for od in np.linspace(SPLINE_OD_RANGE[0], SPLINE_OD_RANGE[1], 26):
        for shrink in np.linspace(HOLE_SHRINK_RANGE[0], HOLE_SHRINK_RANGE[1], 16):
            bites = [(od - (d - shrink)) / 2 for d in HORN_HOLES]
            first = next((i for i, b in enumerate(bites) if b > 0), None)
            if first is None or first + 1 >= len(bites):
                ran_out += 1
                continue
            picks.append(bites[first + 1])
    need("rule 'first that grips, then one more notch' gives a good press fit", ran_out == 0 and
         BITE_RANGE[0] - 1e-9 <= min(picks) and max(picks) <= BITE_RANGE[1] + 1e-9,
         f"teeth cut {min(picks):.3f} to {max(picks):.3f} mm each side, {ran_out} cases run out of sizes")
    lo, hi = [TAB_TOP + s + PH_FLOOR - HORN_TOP for s in SPLINE_TOP_RANGE]
    print(f"  printed horn top: {lo:+.1f} to {hi:+.1f} mm from the design height (coupler checked over that range below)")
    need("arm is thicker than the groove is deep (coupler rests on the arm)", PH_ARM[2] > GROOVE_D,
         f"{PH_ARM[2]} vs {GROOVE_D} mm")
    need("arm stays under the coupler plate", PH_ARM[0] / 2 <= 11.0, f"{PH_ARM[0] / 2} mm each way, plate is 11")
    body = box(-12.2 / 2, 12.2 / 2, BODY_Y - 22.9 / 2, BODY_Y + 22.9 / 2, TAB_TOP - SERVO_TAB_T - 16.0, TAB_TOP + 4.5)
    backlash = []
    for s in (SPLINE_TOP_RANGE[0], sum(SPLINE_TOP_RANGE) / 2, SPLINE_TOP_RANGE[1]):
        spline_top = TAB_TOP + s
        top = spline_top + PH_FLOOR
        tag = f"shaft top {s:.1f}"
        for d in (HORN_HOLES[0], HORN_HOLES[-1]):
            for ang in (-TURN, 0.0, TURN):
                for off in ((0, 0), (SHAFT_OFF_MAX, 0), (-SHAFT_OFF_MAX, -SHAFT_OFF_MAX)):
                    h = printed_horn(d, top, ang, *off)
                    lbl = f"horn {d:.2f}, {tag}, {ang:+.0f}, off {off}"
                    apart(lbl, h, "base", ba)
                    apart(lbl, h, "servo top", servo_top(spline_top).translate((off[0], off[1], 0)) + body)
        for off in ((0, 0), (SHAFT_OFF_MAX, 0), (-SHAFT_OFF_MAX, -SHAFT_OFF_MAX)):
            h = printed_horn(HORN_HOLES[0], top, 0, *off)
            cp = coupler(top, 0.0, off[1], arm=True)
            apart(f"horn in the groove, {tag}, off {off}", h, "coupler", cp)
            rests = (cp.translate((0, 0, -0.2)) ^ h).volume()
            need(f"coupler rests on the arm, {tag}, off {off}", rests > 0.5, f"{rests:.1f} mm3 when pushed down 0.2 mm")
            for sign in (-1, 1):
                a = 0.0
                while a < 6.0:
                    a += 0.05
                    turned = printed_horn(HORN_HOLES[0], top, 0, 0, 0).rotate((0, 0, sign * a)).translate((off[0], off[1], 0))
                    if (turned ^ cp).volume() > 0.01:
                        break
                backlash.append(a)
            apart(f"coupler on the printed horn, {tag}, off {off}", cp, "base", ba)
            apart(f"coupler on the printed horn, {tag}", cp, "head", hd)
            apart(f"coupler on the printed horn, {tag}", cp, "rollers", rl)
        z0 = top - GROOVE_D
        grip = (z0 + COUPLER_T + PIN_H - 1.0) - (CONE_TOP + 1.0)
        spare = SLOT_TOP + (PIN_R + PIN_CLEAR) - (PIN_R - 1.0) - (z0 + COUPLER_T + PIN_H)
        need(f"pin grips the head, printed horn, {tag}", grip >= 4.0 and spare >= 3.0,
             f"{grip:.1f} mm of full-width grip, {spare:.1f} mm spare above")
    horn_play = max(backlash)
    need("arm turns the coupler with little slack", horn_play <= 2.0, f"about +-{horn_play:.1f} degrees")
    total = math.degrees(PIN_CLEAR / PIN_Y) + horn_play
    need("head wobble with the printed horn", total <= 5.0, f"about +-{total:.1f} degrees")
    pieces = [len(printed_horn_local(d, i + 1).decompose()) for i, d in enumerate(HORN_HOLES)]
    need("each printed horn is one piece", pieces == [1] * 6, f"{pieces}")
    need("horn set has 12 horns", len(horn_set().decompose()) == 12, f"{len(horn_set().decompose())} pieces")

    print("Printing: nothing prints over air where a part has to slide:")
    printed = print_orientations(parts)
    allowed = {
        "head": [("ceiling inside the head over the coupler: printed on support, which pulls out of the open hole",
                  lambda p: abs(p[2] - CONE_TOP) < 0.3)],
        "coupler": [("groove ceiling over the horn's arm: an 8 mm bridge, open underneath and easy to clean",
                     lambda p: p[1] <= 8.1 and abs(p[2] - GROOVE_D) < 0.3)],
    }
    for name, m in printed.items():
        bad, ok_notes = [], set()
        for p in over_air(m):
            area, width, z, _ = p
            if width <= BRIDGE_OK or area < 3.0:
                continue
            why = [txt for txt, rule in allowed.get(name, []) if rule(p)]
            if why:
                ok_notes.add(why[0])
            else:
                bad.append(f"{width:.1f} mm wide at z {z:.1f} ({area:.0f} mm2)")
        need(f"{name}: no wide surface over air", not bad,
             "; ".join(bad) if bad else ("only short spans" + ("; " + "; ".join(sorted(ok_notes)) if ok_notes else "")))
    widest = max(width for p_ in printed.values() for _, width, _, _ in [q for q in over_air(p_)] if width <= BRIDGE_OK)
    print(f"  widest short span anywhere: {widest:.1f} mm")
    lift = 0.0
    pins_m = union(lock_pins(bump=False))
    while lift < 3.0 and (pins_m.translate((0, 0, lift + 0.1)) ^ ba).volume() < 0.01:
        lift += 0.1
    need("lock pins catch the sloped ledge", lift <= 1.0, f"head can lift {lift:.1f} mm before the pins catch")
    right_pin = lock_pins(bump=False)[1]
    wrong = {"upside down": right_pin.mirror((0, 0, 1)).translate((0, 0, 2 * KEY_Z0 + KEY_T)),
             "in the other side's hole": right_pin.translate((-2 * KEY_X, 0, 0))}
    stuck = {k: (m ^ hd).volume() for k, m in wrong.items()}
    need("a lock pin put in the wrong way won't slide in", all(v > 1.0 for v in stuck.values()),
         ", ".join(f"{k}: {v:.0f} mm3 in the way" for k, v in stuck.items()))

    print("Each part is one solid piece:")
    for name in ("base", "head", "coupler", "top_bar", "roller_cage"):
        m = parts[name]
        pieces = len(m.decompose())
        need(f"{name} is one piece", pieces == 1 and m.status().name == "NoError", f"{pieces} piece(s)")
    return problems


def main():
    out = HERE / "stl"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.stl"):
        old.unlink()
    out3 = HERE / "3mf"
    out3.mkdir(exist_ok=True)
    for old in out3.glob("*.3mf"):
        old.unlink()
    parts = {"base": base(), "head": head(), "coupler": coupler(), "top_bar": top_bar(),
             "roller_cage": roller_cage(), "rollers": rollers()}
    top = bar_top = top_bar().bounding_box()[5]
    print(f"MIMO: base {BASE_W:.0f} x {BASE_D:.0f} mm, head {PED_W:.0f} mm wide, about {top - BASE_BOT:.0f} mm tall\n")
    problems = check(parts)

    print("\nFiles to print:")
    total = 0.0
    for name, m in print_orientations(parts).items():
        save_stl(m, out / f"{name}.stl")
        save_3mf(m, out3 / f"{name}.3mf", name)
        x0, y0, z0, x1, y1, z1 = m.bounding_box()
        infill = 0.4 if name == "base" else 0.15
        skin = min(m.volume(), m.surface_area() * 1.0)
        grams = (skin + infill * (m.volume() - skin)) / 1000 * 1.24
        total += grams
        print(f"  {name + '.stl':17} {x1 - x0:6.1f} x {y1 - y0:6.1f} x {z1 - z0:6.1f} mm  about {grams:4.0f} g"
              f"  downward faces {overhang_area(m):5.0f} mm2")
        if max(x1 - x0, y1 - y0) > 172:
            problems.append(f"{name} leaves no room for a brim on a 180 mm printer")
        if z1 - z0 > 175:
            problems.append(f"{name} is too tall for a 180 mm printer")
    print(f"  about {total:.0f} g of PLA in total (base at 40% infill, the rest 15%).")
    print("  Supports off, except the head: supports on the build plate only (they fill the hole underneath).")

    if "--no-render" not in sys.argv:
        import render
        render.all_views(parts, HERE / "renders")

    print("\n" + ("All checks passed." if not problems else "PROBLEMS:\n  " + "\n  ".join(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
