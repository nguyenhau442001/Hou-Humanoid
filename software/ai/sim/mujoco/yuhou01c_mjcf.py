#!/usr/bin/env python3
"""YuHou-01 Rev.C, Phase 1 (hip and ankle), as a MuJoCo model. Rev.A and Rev.B are not touched: this file builds on the
Rev.B generator and changes only the hip, the ankle and what they force (pelvis, mass budget).

Phase 1 changes (why, evidence and trade-offs: docs/engineering/yuhou01_revc_phase1.md):
- Hip roll: RS04 through a 2:1 timing belt; the motor sits above the hip on the yaw link, the belt behind it.
  Joint rating 35 x 2 x 0.9 = 63 Nm rated, 216 Nm peak (enclosed RS04 rating, 90 % transmission efficiency assumed).
- Knee: the Rev.B 2:1 linkage, now also derated: 63 / 216 Nm. Direct RS04 joints are rated 35 Nm, not 40.
- Hip pitch: RS04 direct, outboard of the belt housing.
- Hip yaw: RS03 in the pelvis, above the hip roll motor; waist RS04 above the yaw motors, in the lower torso.
- Ankle: two RS03 high on the shank drive pitch and roll through cranks and rods (ankle_linkage.py). In MuJoCo the two
  loops are two fixed tendons whose coefficients are the linkage Jacobian at neutral; their actuators are the motors.
  The real Jacobian changes over the workspace (condition number up to 1.31), which this model leaves out.
- Actuator envelopes (real RS04 / RS03 sizes) are collision-only geoms in group 4, so clearance_yuhou01.py --envelopes
  can check motor against motor and motor against frame.
Shell: Rev.B's, except the pelvis, hips and shanks, which are reshaped only as far as the new actuators need. No
cosmetic work in Phase 1.

    python3 sim/mujoco/yuhou01c_mjcf.py           # writes yuhou01c.xml
    python3 sim/mujoco/yuhou01c_mjcf.py --check   # exit 1 if yuhou01c.xml is out of date
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ankle_linkage as AL  # noqa: E402
import yuhou01_mjcf as A  # noqa: E402
import yuhou01b_mjcf as B  # noqa: E402

OUT = HERE / "yuhou01c.xml"
H = A.H
g = B.g
ETA = 0.9                                              # assumed efficiency of each 2:1 stage
# RS04 rating used everywhere for Rev.C: the enclosed figure (35 Nm, datasheet value with a 220 x 200 mm heat sink),
# not the 40 Nm of the 345 x 345 mm sink, until a thermal test shows the robot's own heat path does better.
RS04_RATED, RS04_PEAK = 35.0, 120.0
HIP_HALF = 0.100                                       # hip joint half spacing (200 mm), chosen in the Phase 1 report

ACT = {**B.ACT, "RS04": (RS04_RATED, RS04_PEAK, 800.0, 20.0),
       "RS04x2": (RS04_RATED * 2 * ETA, RS04_PEAK * 2 * ETA, 1600.0, 40.0), "LINK": (0.0, 0.0, 0.0, 0.0)}
DRIVE = {"hip_roll": "RS04x2", "knee": "RS04x2", "ankle_pitch": "LINK", "ankle_roll": "LINK"}
LEG = [(n, ax, lo, hi, DRIVE.get(n, act)) for n, ax, lo, hi, act in B.LEG]
ARM, BODY = B.ARM, B.BODY
MASS = {**B.MASS, "pelvis": 6.0, "hip_yaw": 2.3, "shank": 2.9, "foot": 0.8}   # body totals, motors included
MOTOR_KG = {"RS04": 1.42, "RS03": 0.88, "XM430": 0.082}       # datasheet masses, carried by the actuator envelopes
SHANK = 0.421                                          # knee to ankle joint, m
HIP_BALL = 0.085                                       # hip ball radius, m
HIP_PITCH_Y = 0.056                                    # hip pitch RS04 centre, out from the leg axis, m
THIGH_TOP = 0.083                                      # top of the thigh's navy block below the hip axis, m

GEOM = AL.Geometry()
J0 = AL.jacobian(GEOM, 0.0, 0.0)                       # d(crank angles)/d(pitch, roll) at neutral
RS03_RATED, RS03_PEAK, RS03_KP, RS03_KV = B.ACT["RS03"]


def env(kind, size, pos, motor=None, **kw):
    """Collision-only envelope; a motor's envelope also carries the motor's mass (see place_motor_mass)."""
    if motor:
        kw["mass"] = MOTOR_KG[motor]
    extra = "".join(f' {k}="{v}"' for k, v in kw.items())
    return f'<geom class="env" type="{kind}" size="{size}" pos="{pos}"{extra}/>'


def envelopes(body, s):
    """Actuator and frame envelopes, real outer sizes: RS04 120 x 56 mm, RS03 106 x 56 mm (diameter x length)."""
    y = lambda v: f"{v * s:.3f}"                                        # noqa: E731
    shapes = {
        "pelvis": [env("cylinder", "0.053 0.028", f"0 {HIP_HALF} 0.26", "RS03"),     # hip yaw RS03, left
                   env("cylinder", "0.053 0.028", f"0 {-HIP_HALF} 0.26", "RS03"),    # hip yaw RS03, right
                   env("box", "0.06 0.015 0.08", "0 0 0.11")],                       # central pelvis frame
        "torso_link": [env("cylinder", "0.06 0.028", "0 0 0.23", "RS04")],            # waist RS04
        "hip_yaw_link": [env("cylinder", "0.06 0.028", "0 0 0.16", "RS04", euler="0 90 0"),  # hip roll RS04
                         env("box", "0.012 0.045 0.125", "-0.08 0 0.08")],   # 2:1 belt housing, behind the pitch motor
        "hip_roll_link": [env("cylinder", "0.06 0.028", f"0 {y(HIP_PITCH_Y)} 0", "RS04", euler="90 0 0")],  # hip pitch
        "thigh_link": [env("cylinder", "0.06 0.028", "0 0 -0.15", "RS04", euler="90 0 0")],  # knee RS04 (+ linkage)
        "shank_link": [env("cylinder", "0.053 0.028", f"{GEOM.ax + GEOM.r:.3f} {GEOM.ay} {GEOM.h - SHANK:.3f}",
                           "RS03", euler="90 0 0"),
                       env("cylinder", "0.053 0.028", f"{GEOM.ax + GEOM.r:.3f} {-GEOM.ay} {GEOM.h - SHANK:.3f}",
                           "RS03", euler="90 0 0")],                                  # ankle RS03 pair
    }
    return "".join(shapes.get(body, []))


def shell(body, s):
    y = lambda v: f"{v * s:.3f}"                                        # noqa: E731
    new = {
        "pelvis": [g("rbox", "0.1 0.165 0.035", "0 0 0.26", "white")],   # belt over the hip yaw RS03s, below the waist
        "hip_yaw_link": [g("rbox", "0.042 0.068 0.1225", "-0.008 0 0.1125", "white"),  # white like the pelvis, so the
                         g("rbox", "0.016 0.05 0.13", "-0.08 0 0.08", "white")],        # leg starts at the hip ball
        "hip_roll_link": [g("cylinder", "0.066 0.032", f"0 {y(HIP_PITCH_Y)} 0", "navy",  # 3 mm past the hip ball
                            euler="90 0 0")],
        "thigh_link": [g("sphere", f"{HIP_BALL:g}", "0 0 0", "navy"),  # hip ball: all three hip axes cross at its
                       g("rbox", f"0.075 0.075 {(0.39 - THIGH_TOP) / 2:g}",   # centre, so no hip motion sweeps it
                         f"0 0 {-(0.39 + THIGH_TOP) / 2:g}", "white"),        # into anything; one thigh block
                       g("capsule", "0.012", None, "navy", fromto="-0.07 0 -0.17 -0.07 0 -0.4")],
        "torso_link": [g("rbox", "0.1 0.135 0.035", "0 0 0.235", "navy"),          # waist band over the waist RS04
                       chest(s)],
        "shank_link": [g("cylinder", "0.06 0.065", "0 0 0", "navy", euler="90 0 0"),
                       g("rbox", "0.014 0.05 0.05", "0.063 0 0", "white"),
                       g("rbox", "0.004 0.03 0.012", "0.077 0 0.005", "orange"),
                       g("rbox", "0.063 0.075 0.1625", "0 0 -0.2075", "white"),                 # one shank block
                       g("rbox", "0.045 0.06 0.011", f"0 0 {-(SHANK - 0.047):.3f}", "navy"),  # ankle cuff, ends 36 mm
                       g("capsule", "0.008", None, "grey",       # above the joint: the foot's rim rises 33 mm at 50 deg
                         fromto=f"{GEOM.ax:.3f} {GEOM.ay} -0.39 {GEOM.ax:.3f} {GEOM.ay} -0.19"),
                       g("capsule", "0.008", None, "grey",
                         fromto=f"{GEOM.ax:.3f} {-GEOM.ay} -0.39 {GEOM.ax:.3f} {-GEOM.ay} -0.19")],
        "ankle_link": [g("cylinder", "0.04 0.045", "0 0 0", "navy", euler="90 0 0"),   # cardan, coaxial with pitch
                       g("cylinder", "0.02 0.052", "0 0 0", "navy", euler="0 90 0")],     # its roll pins
    }
    out = "".join(new[body]) if body in new else B.shell(body, s)
    return out + envelopes(body, s)


def chest(s):
    """Rev.B chest without its abdomen and frame band, so the navy waist band shows between chest and pelvis; the
    screen and flag sit 1-3 mm proud of the pearl panel (front at x 0.153) instead of 6-12 mm."""
    swap = {("rbox", "0.105 0.14 0.045", "0 0 0.03", "navy"): None,
            ("rbox", "0.115 0.138 0.07", "0 0 0.125", "white"): None,
            ("rbox", "0.128 0.142 0.014", "0 0 0.205", "navy"): None,
            ("rbox", "0.145 0.145 0.13", "0 0 0.315", "white"): ("rbox", "0.145 0.145 0.095", "0 0 0.35", "white"),
            ("rbox", "0.005 0.045 0.024", "0.156 0 0.3", "grey"):
                ("rbox", "0.0005 0.045 0.024", "0.1535 0 0.3", "grey"),
            ("rbox", "0.004 0.038 0.017", "0.159 0 0.3", "visor"):
                ("rbox", "0.001 0.038 0.017", "0.154 0 0.3", "visor"),
            ("box", "0.002 0.026 0.003", "0.163 0 0.3", "cyan"): ("box", "0.0005 0.026 0.003", "0.1555 0 0.3", "cyan"),
            ("rbox", "0.003 0.018 0.012", "0.156 -0.07 0.385", "red"):
                ("rbox", "0.0005 0.018 0.012", "0.1535 -0.07 0.385", "red"),
            ("sphere", "0.005", "0.158 -0.07 0.385", "yellow"):
                ("ellipsoid", "0.0005 0.005 0.005", "0.1545 -0.07 0.385", "yellow")}
    out = B.shell("torso_link", s)
    for old, new in swap.items():
        assert g(*old) in out, old
        out = out.replace(g(*old), g(*new) if new else "")
    return out


def place_motor_mass(xml):
    """Move each motor's mass from its body's collision geom onto the motor's envelope: a body keeps its budget
    mass (MASS), but its CoM and inertia follow where the motors are."""
    stack, col, motors = [], {}, {}
    for t in re.finditer(r'<body name="(\w+)"|</body>|<geom [^>]*/>', xml):
        if t.group(1):
            stack.append(t.group(1))
        elif t.group(0) == "</body>":
            stack.pop()
        elif stack and 'class="col"' in t.group(0):
            col.setdefault(stack[-1], []).append(t)
        elif stack and 'class="env"' in t.group(0) and "mass=" in t.group(0):
            kg = float(re.search(r'mass="([\d.]+)"', t.group(0)).group(1))
            motors[stack[-1]] = motors.get(stack[-1], 0.0) + kg
    out, last = [], 0
    for b in sorted(motors, key=lambda b: col[b][0].start()):
        assert len(col[b]) == 1, f"{b}: motor mass needs exactly one collision geom"
        t = col[b][0]
        total = float(re.search(r'mass="([\d.]+)"', t.group(0)).group(1))
        frame = round(total - motors[b], 4)
        assert frame > 0, f"{b}: motors ({motors[b]} kg) outweigh the body budget ({total} kg)"
        out += [xml[last:t.start()], re.sub(r'mass="[\d.]+"', f'mass="{frame:g}"', t.group(0))]
        last = t.end()
    return "".join(out) + xml[last:]


def ankle_tendons():
    """Two fixed tendons per leg; tendon value = crank angle (linearised at neutral); one RS03 on each."""
    ten, act = [], []
    for side in "lr":
        sign = 1 if side == "l" else -1                      # roll mirrors on the right
        for k, name in ((0, "a"), (1, "b")):
            t = f"{side}_ankle_{name}"
            ten.append(f'    <fixed name="{t}"><joint joint="{side}_ankle_pitch_joint" coef="{J0[k, 0]:.4f}"/>'
                       f'<joint joint="{side}_ankle_roll_joint" coef="{sign * J0[k, 1]:.4f}"/></fixed>')
            act.append(f'    <position name="{t}" tendon="{t}" kp="{RS03_KP}" kv="{RS03_KV}" '
                       f'forcerange="-{RS03_PEAK} {RS03_PEAK}"/>')
    return "\n".join(ten), "\n".join(act)


OVERRIDES = {**B.OVERRIDES, "MODEL": "yuhou01c", "ACT": ACT, "LEG": LEG, "MASS": MASS, "HIP_Y": HIP_HALF,
             "RB_RES": 32}                          # finer shells: no facets on the long leg blocks

# ratings per actuator name, for check_yuhou01.py (the ankle motors are tendon actuators)
RATED = {f"{s}_ankle_{k}": RS03_RATED for s in "lr" for k in "ab"}


def mjcf():
    saved = {k: getattr(A, k) for k in OVERRIDES}
    saved_shell = A.shell
    try:
        for k, v in OVERRIDES.items():
            setattr(A, k, v)
        A.shell = shell
        xml = A.mjcf()
    finally:
        for k, v in saved.items():
            setattr(A, k, v)
        A.shell = saved_shell
    lines = [ln for ln in xml.split("\n") if "_ankle_pitch_joint\" joint=" not in ln
             and "_ankle_roll_joint\" joint=" not in ln]
    xml = "\n".join(lines)
    ten, act = ankle_tendons()
    xml = xml.replace("  <actuator>", f"  <tendon>\n{ten}\n  </tendon>\n  <actuator>")
    xml = xml.replace("  </actuator>", f"{act}\n  </actuator>")
    return place_motor_mass(xml.replace('    <default class="vis">',
                                        '    <default class="env"><geom contype="0" conaffinity="0" group="4" mass="0" '
                                        'rgba="1 0.3 0.2 0.35"/></default>\n    <default class="vis">'))


def main():
    text = mjcf()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            print(f"{OUT.name} is out of date: run yuhou01c_mjcf.py")
            return 1
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
