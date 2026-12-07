"""YuHou-01 Rev.D6 concept shell — 1,74 m home companion humanoid (appearance model, not the frame)."""
import math

import build123d as bd
from cad import model

WHITE = "#F2F4F7"
NAVY = "#1B2A4A"
ORANGE = "#F08A24"
CYAN = "#38C8EE"
INK = "#0E1830"
SOFT = "#3B4A66"
BEZEL = "#E4E9F0"
RED = "#DA251D"
YEL = "#FFCD00"

H = 1740.0
FRONT = -1  # face looks toward -Y
GROOVE = 1.2  # panel-line groove depth (mm)


def tag(shape, label, color):
    shape.label = label
    shape.color = color
    return shape


def ring_loft(stations):
    """Smooth loft through circular/elliptic stations [(z, rx, ry, x, y)]."""
    secs = [bd.Pos(x, y, z) * bd.Ellipse(rx, ry) for z, rx, ry, x, y in stations]
    return bd.loft(secs, ruled=False)


def rrect_loft(stations):
    """Smooth loft through rounded rectangles [(z, w, d, r)]."""
    secs = [bd.Pos(0, 0, z) * bd.RectangleRounded(w, d, r) for z, w, d, r in stations]
    return bd.loft(secs, ruled=False)


def groove(part, z, r, x=0.0, y=0.0):
    """Cut a U panel line around a round limb at height z."""
    return part - bd.Pos(x, y, z) * bd.Torus(r, GROOVE)


def slab_xz(w, h, r, t, x, y, z):
    """Rounded plate lying in the XZ plane (faces ±Y), centred at (x, y, z)."""
    s = bd.extrude(bd.RectangleRounded(w, h, r), t)  # along +Z
    s = bd.Rot(90, 0, 0) * s                          # now thickness along -Y
    return bd.Pos(x, y + t / 2, z) * bd.Pos(0, 0, 0) * s


# ---------------- head ----------------
def head_parts():
    zc = H - 142
    # one smooth super-elliptic loft front→nape: flat face plane, no envelope creases

    def ysec(y, w, h, r, dz=0.0):
        pl = bd.Plane(origin=(0, y, zc + dz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        return pl * bd.RectangleRounded(w, h, r)
    b = bd.loft([ysec(-141, 288, 272, 104), ysec(-128, 300, 284, 112), ysec(10, 300, 284, 116),
                 ysec(80, 286, 270, 118, 2), ysec(120, 246, 232, 108, 6), ysec(141, 150, 140, 68, 10)],
                ruled=False)
    parts = [tag(b, "head_shell", WHITE)]
    yf = -141
    parts.append(tag(slab_xz(252, 182, 50, 8, 0, yf - 2, zc + 6), "face_bezel", BEZEL))
    parts.append(tag(slab_xz(232, 158, 42, 3, 0, yf - 8.5, zc + 6), "face_screen", NAVY))
    # the 2.5D cover glass is added at render time (render.py), 2-3 mm in front of the display
    for sx in (-1, 1):
        eye = bd.Pos(sx * 48, yf - 9.8, zc + 14) * (bd.Rot(90, 0, 0) * bd.extrude(bd.Ellipse(28, 32), 0.8))
        pup = bd.Pos(sx * 48, yf - 10.4, zc + 10) * (bd.Rot(90, 0, 0) * bd.extrude(bd.Ellipse(14, 18), 1.0))
        hl = bd.Pos(sx * 48 + 8, yf - 10.9, zc + 24) * (bd.Rot(90, 0, 0) * bd.extrude(bd.Circle(6), 0.8))
        parts += [tag(eye, f"eye_{'l' if sx > 0 else 'r'}", CYAN), tag(pup, f"pupil_{'l' if sx > 0 else 'r'}", INK),
                  tag(hl, f"eye_glint_{'l' if sx > 0 else 'r'}", "#FFFFFF")]
        side = 'l' if sx > 0 else 'r'
        pod = bd.Pos(sx * 150, 4, zc) * (bd.Rot(0, 90, 0) * bd.extrude(bd.RectangleRounded(96, 86, 34), 10, both=True))
        slot = bd.Pos(sx * 160, 4, zc) * bd.Box(4, 5, 66)
        pod = pod - slot
        stripe = bd.Pos(sx * 159.5, 4, zc) * bd.Box(3, 4.6, 64)
        stripe = bd.fillet(stripe.edges().filter_by(bd.Axis.X), 1.5)
        parts += [tag(pod, f"ear_pod_{side}", WHITE), tag(stripe, f"ear_mic_stripe_{side}", ORANGE)]
    smile = bd.Pos(0, yf - 10.5, zc - 50) * (bd.Rot(90, 0, 0) *
                                             bd.extrude(bd.SlotArc(bd.CenterArc((0, 30), 32, 225, 90), 5), 1.2))
    parts.append(tag(smile, "smile", CYAN))
    cam = bd.Pos(0, yf + 6, H - 30) * (bd.Rot(90, 0, 0) * bd.Cylinder(9, 6))
    parts.append(tag(cam, "forehead_camera", INK))
    return parts


# ---------------- torso ----------------
def torso_parts():
    p = []
    neck = bd.loft([bd.Pos(0, 0, 1410) * bd.Ellipse(54, 46), bd.Pos(0, 0, 1470) * bd.Ellipse(36, 32)])
    p.append(tag(neck, "neck", NAVY))
    shell = rrect_loft([(1008, 300, 204, 80), (1080, 310, 210, 85), (1220, 350, 240, 95),
                        (1330, 364, 246, 100), (1396, 330, 236, 98), (1424, 150, 140, 60)])
    # back: removable battery/service hatch with a real 1.2 mm panel gap, recessed handle, vents
    hz, hw, hh = 1215, 224, 240
    hatch_zone = bd.Pos(0, 130, hz) * bd.Box(hw, 140, hh)
    gap_zone = bd.Pos(0, 130, hz) * bd.Box(hw + 2 * GROOVE, 140, hh + 2 * GROOVE)
    hatch = shell & hatch_zone
    shell = shell - gap_zone
    # tool-less hatch (hidden latches), magnetic accessory rail down the spine line
    hatch = hatch - bd.Pos(0, 132, hz) * bd.Box(14, 20, 150)
    rail = bd.Pos(0, 117, hz) * bd.Box(12, 4, 148)
    rail = bd.fillet(rail.edges().filter_by(bd.Axis.Y), 5)
    p.append(tag(rail, "mag_rail", INK))
    shell = shell - bd.Pos(0, 120, 1372) * bd.Box(124, 30, 30)  # handle pocket
    handle = bd.Pos(0, 110, 1372) * bd.Box(118, 6, 26)
    p.append(tag(shell, "torso_shell", WHITE))
    p.append(tag(hatch, "battery_hatch", WHITE))
    p.append(tag(handle, "handle_recess", INK))
    band = rrect_loft([(958, 284, 188, 78), (1016, 288, 192, 80)])
    p.append(tag(band, "waist_band", NAVY))
    pelvis = rrect_loft([(870, 250, 180, 70), (925, 326, 212, 90), (966, 318, 208, 88)])
    p.append(tag(pelvis, "pelvis_shell", WHITE))
    for sx in (-1, 1):
        bump = bd.Pos(sx * 168, 0, 930) * bd.Box(14, 120, 80)
        bump = bd.fillet(bump.edges(), 6)
        p.append(tag(bump, f"hip_bumper_{'l' if sx > 0 else 'r'}", SOFT))
    yf = -124
    p.append(tag(slab_xz(148, 86, 18, 6, 0, yf - 2, 1275), "chest_bezel", BEZEL))
    p.append(tag(slab_xz(124, 62, 12, 3, 0, yf - 6.5, 1275), "chest_screen", NAVY))
    pts = [(-48, 0), (-16, 0), (-6, 17), (6, -19), (14, 0), (40, 0)]
    beat = bd.Compound([bd.Pos(0, yf - 8.6, 1275) * (bd.Rot(90, 0, 0) * bd.extrude(bd.SlotCenterToCenter(
        ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5, 4, rotation=math.degrees(math.atan2(y2 - y1, x2 - x1))).moved(
        bd.Location(((x1 + x2) / 2, (y1 + y2) / 2, 0))), 1.0)) for (x1, y1), (x2, y2) in zip(pts, pts[1:])])
    p.append(tag(beat, "heartbeat", CYAN))
    # "breathing" status LED: frosted diffuser hidden in the handle pocket's lower lip
    diff = bd.Pos(0, 116, 1359.5) * bd.Box(112, 6, 3)
    p.append(tag(diff, "status_led_diffuser", "#9FE3F5"))
    return p


# ---------------- limbs (build robot-left at +X, mirror) ----------------
def arm_parts(sx, side):
    x = sx * 228
    p = []
    piv = bd.Pos(x, 0, 1384) * bd.Sphere(44)
    p.append(tag(piv, f"shoulder_joint_{side}", NAVY))
    cap = bd.Pos(x, 0, 1388) * bd.scale(bd.Sphere(54), (1.0, 1.0, 0.85))
    cap = cap - bd.Pos(x, 0, 1388 - 60) * bd.Box(140, 140, 80)
    p.append(tag(cap, f"shoulder_cap_{side}", WHITE))
    up = ring_loft([(1104, 31, 31, x, 0), (1250, 36, 36, x, 0), (1342, 37, 37, x, 0)])
    up = groove(up, 1150, 32, x)
    p.append(tag(up, f"upper_arm_{side}", WHITE))
    elb = bd.Pos(x, 0, 1078) * bd.Sphere(36)
    p.append(tag(elb, f"elbow_joint_{side}", NAVY))
    cup = bd.Pos(x, 26, 1078) * bd.scale(bd.Sphere(34), (0.9, 0.6, 1.0))
    p.append(tag(cup, f"elbow_cup_{side}", WHITE))
    fa = ring_loft([(830, 25, 25, x, 0), (930, 33, 33, x, 0), (1010, 37, 37, x, 0), (1050, 33, 33, x, 0)])
    fa = groove(fa, 980, 36, x)
    p.append(tag(fa, f"forearm_{side}", WHITE))
    wr = bd.Pos(x, 0, 815) * bd.Cylinder(30, 28)
    p.append(tag(wr, f"wrist_{side}", NAVY))
    hand = bd.Pos(x, 0, 745) * bd.scale(bd.Sphere(40), (0.8, 0.6, 1.75))
    thumb = bd.Pos(x - sx * 30, -14, 770) * bd.scale(bd.Sphere(14), (1, 1, 2.0))
    hand = (hand + thumb).moved(bd.Location((0, 0, 0)))
    hand = bd.Rot(0, 0, 0) * hand
    hand = hand.rotate(bd.Axis((x, 0, 801), (0, 1, 0)), sx * 6).rotate(bd.Axis((x, 0, 801), (1, 0, 0)), -10)
    p.append(tag(hand, f"hand_{side}", WHITE))
    return p


def leg_parts(sx, side):
    x = sx * 85
    p = []
    hip = bd.Pos(x, 0, 852) * (bd.Rot(0, 90, 0) * bd.Cylinder(42, 120))
    p.append(tag(hip, f"hip_joint_{side}", NAVY))
    th = ring_loft([(544, 50, 52, x, 0), (700, 56, 58, x, 0), (820, 58, 60, x, 0), (850, 56, 58, x, 0)])
    th = groove(th, 610, 52, x)
    p.append(tag(th, f"thigh_{side}", WHITE))
    kn = bd.Pos(x, 0, 496) * bd.scale(bd.Sphere(52), (1.05, 1.0, 0.95))
    p.append(tag(kn, f"knee_joint_{side}", NAVY))
    cap = bd.Pos(x, -34, 500) * bd.scale(bd.Sphere(46), (1.0, 0.55, 1.05))
    p.append(tag(cap, f"knee_cap_{side}", WHITE))
    acc = bd.Pos(x, -42, 500) * (bd.Rot(90, 0, 0) * bd.Torus(41, 1.6))
    p.append(tag(acc, f"knee_accent_ring_{side}", ORANGE))
    sh = ring_loft([(138, 35, 36, x, 2), (220, 40, 44, x, 8),
                   (330, 50, 56, x, 12), (400, 52, 54, x, 6), (452, 50, 50, x, 0)])
    sh = groove(sh, 420, 51, x)
    p.append(tag(sh, f"shin_{side}", WHITE))
    an = bd.Pos(x, 0, 116) * bd.Cylinder(40, 46)
    p.append(tag(an, f"ankle_{side}", NAVY))
    # foot: tapered toe + curved instep, toe toward -Y
    foot = bd.loft([bd.Pos(x, 20, 30) * bd.RectangleRounded(150, 280, 60),
                    bd.Pos(x - sx * 8, 30, 70) * bd.RectangleRounded(128, 220, 55),
                    bd.Pos(x - sx * 12, 40, 100) * bd.RectangleRounded(88, 120, 40)], ruled=False)  # outer chamfer
    foot = bd.Pos(0, -40, 0) * foot
    p.append(tag(foot, f"foot_{side}", WHITE))
    sole = bd.Pos(x, -20, 15) * bd.extrude(bd.RectangleRounded(172, 300, 70), 15, both=True)
    p.append(tag(sole, f"sole_bumper_{side}", SOFT))
    for dy in (-60, 40):  # magnetic charging contacts for the floor dock
        pad = bd.Pos(x, -20 + dy, 0.6) * bd.Cylinder(9, 1.2)
        p.append(tag(pad, f"dock_contact_{side}_{'a' if dy < 0 else 'b'}", "#C9A24B"))
    return p


def flag():
    r, x0, z = 38.5, 228, 1290
    loc = bd.Location((x0 + r * math.cos(math.radians(45)), -r * math.sin(math.radians(45)), z), (0, 0, -45))
    f = loc * bd.Box(2, 36, 24)
    star_pts = [(7 * math.cos(math.radians(90 + i * 36)) * (1 if i % 2 == 0 else 0.4),
                 7 * math.sin(math.radians(90 + i * 36)) * (1 if i % 2 == 0 else 0.4)) for i in range(10)]
    star = bd.extrude(bd.make_face(bd.Polyline(*star_pts, close=True)), 1.4)
    star = loc * bd.Pos(1.0, 0, 0) * (bd.Rot(0, 90, 0) * bd.Rot(0, 0, 90) * star)
    return [tag(f, "flag_vn", RED), tag(star, "flag_star", YEL)]


@model
def yuhou01():
    head = []
    for h in head_parts():
        lbl, col = h.label, h.color
        h = bd.Pos(0, 0, -12) * h.rotate(bd.Axis((0, 0, 1440), (1, 0, 0)), 3)
        h.label, h.color = lbl, col
        head.append(h)
    parts = head + torso_parts() + flag()
    for sx, side in ((1, "l"), (-1, "r")):
        parts += arm_parts(sx, side) + leg_parts(sx, side)
    asm = bd.Compound(children=parts)
    asm.label = "YuHou-01_RevD5"
    return asm


if __name__ == "__main__":
    yuhou01()
